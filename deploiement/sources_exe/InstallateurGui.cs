// ============================================================
//  DentalStock-Installateur.exe  -  Installeur graphique autonome
// ============================================================
//
//  UN SEUL fichier a telecharger depuis la page "Releases" de GitHub.
//  Double-clic => fenetre graphique (barre de progression, aucune
//  console). L'installeur :
//    1. cherche la derniere Release du depot et y trouve le paquet
//       "complet" (ZIP contenant l'app + python_embed avec dependances) ;
//    2. le telecharge depuis GitHub ;
//    3. l'extrait dans le dossier choisi (defaut : %LOCALAPPDATA%\DentalStock) ;
//    4. configure le pare-feu (port 5000) via une elevation Windows ;
//    5. cree le raccourci Bureau + le demarrage automatique ;
//    6. propose un bouton "Lancer DentalStock".
//
//  Outils : compilateur C# fourni avec Windows (.NET Framework),
//  interface WinForms. AUCUN outil tiers.
//
//  Compilation : voir deploiement\sources_exe\compiler_exe.bat
//  (cible winexe = pas de fenetre console).
// ============================================================
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

class DentalStockInstallateurGui
{
    // ---- Configuration ----
    const string REPO = "Klency/DentalStock";
    const string ASSET_MOTCLE = "complet";   // le ZIP du paquet doit contenir ce mot
    const int PORT = 5000;
    const string TITRE = "Installation de DentalStock";
    const string REGLE_PAREFEU = "DentalStock (Python embarque)";

    // ---- Controles ----
    static Form form;
    static TextBox txtDossier;
    static Button btnParcourir, btnInstaller, btnLancer, btnFermer;
    static ProgressBar barre;
    static Label lblStatut;
    static TextBox journal;
    static string dossierInstall;

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        ConstruireFenetre();
        Application.Run(form);
    }

    static void ConstruireFenetre()
    {
        form = new Form
        {
            Text = TITRE,
            ClientSize = new Size(560, 448),
            FormBorderStyle = FormBorderStyle.FixedDialog,
            StartPosition = FormStartPosition.CenterScreen,
            MaximizeBox = false,
            MinimizeBox = true,
            BackColor = Color.White,
        };
        try { form.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

        var titre = new Label
        {
            Text = "Installation de DentalStock",
            Font = new Font("Segoe UI", 15F, FontStyle.Bold),
            ForeColor = Color.FromArgb(13, 110, 253),
            AutoSize = false, Location = new Point(24, 20), Size = new Size(512, 32),
        };
        var soustitre = new Label
        {
            Text = "Gestion de stock du cabinet dentaire",
            Font = new Font("Segoe UI", 9.5F), ForeColor = Color.Gray,
            AutoSize = false, Location = new Point(24, 52), Size = new Size(512, 20),
        };

        var lblDossier = new Label
        {
            Text = "Dossier d'installation :", Font = new Font("Segoe UI", 9.5F),
            AutoSize = false, Location = new Point(24, 92), Size = new Size(512, 20),
        };
        txtDossier = new TextBox
        {
            Font = new Font("Segoe UI", 9.5F), Location = new Point(24, 114), Size = new Size(410, 26),
            Text = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "DentalStock"),
        };
        btnParcourir = new Button { Text = "Parcourir…", Location = new Point(442, 113), Size = new Size(94, 28) };
        btnParcourir.Click += delegate
        {
            using (var d = new FolderBrowserDialog())
            {
                d.Description = "Choisir le dossier d'installation de DentalStock";
                if (d.ShowDialog() == DialogResult.OK && d.SelectedPath.Length > 0)
                    txtDossier.Text = Path.Combine(d.SelectedPath, "DentalStock");
            }
        };

        lblStatut = new Label
        {
            Text = "Prêt à installer. Une connexion Internet est nécessaire.",
            Font = new Font("Segoe UI", 9.5F), AutoSize = false,
            Location = new Point(24, 156), Size = new Size(512, 20),
        };
        barre = new ProgressBar
        {
            Location = new Point(24, 178), Size = new Size(512, 22),
            Style = ProgressBarStyle.Continuous, Minimum = 0, Maximum = 100,
        };

        journal = new TextBox
        {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
            Font = new Font("Consolas", 8.5F), Location = new Point(24, 212), Size = new Size(512, 158),
            BackColor = Color.FromArgb(248, 249, 250), ForeColor = Color.FromArgb(60, 60, 60),
        };

        btnInstaller = new Button
        {
            Text = "Installer", Font = new Font("Segoe UI", 10F, FontStyle.Bold),
            Location = new Point(24, 384), Size = new Size(150, 40),
            BackColor = Color.FromArgb(13, 110, 253), ForeColor = Color.White, FlatStyle = FlatStyle.Flat,
        };
        btnInstaller.FlatAppearance.BorderSize = 0;
        btnInstaller.Click += delegate { DemarrerInstallation(); };

        btnLancer = new Button
        {
            Text = "Lancer DentalStock", Font = new Font("Segoe UI", 10F, FontStyle.Bold),
            Location = new Point(24, 384), Size = new Size(200, 40),
            BackColor = Color.FromArgb(25, 135, 84), ForeColor = Color.White, FlatStyle = FlatStyle.Flat,
            Visible = false,
        };
        btnLancer.FlatAppearance.BorderSize = 0;
        btnLancer.Click += delegate { LancerApp(); };

        btnFermer = new Button
        {
            Text = "Fermer", Font = new Font("Segoe UI", 9.5F),
            Location = new Point(446, 388), Size = new Size(90, 32),
        };
        btnFermer.Click += delegate { form.Close(); };

        form.Controls.AddRange(new Control[]
        {
            titre, soustitre, lblDossier, txtDossier, btnParcourir,
            lblStatut, barre, journal, btnInstaller, btnLancer, btnFermer,
        });
    }

    // ---- Mises a jour d'interface (thread-safe) ----
    static void Log(string msg)
    {
        if (journal.InvokeRequired) { journal.Invoke((Action)(() => Log(msg))); return; }
        journal.AppendText(msg + "\r\n");
    }
    static void Statut(string msg)
    {
        if (lblStatut.InvokeRequired) { lblStatut.Invoke((Action)(() => Statut(msg))); return; }
        lblStatut.Text = msg;
    }
    static void Progression(int pct)
    {
        if (barre.InvokeRequired) { barre.Invoke((Action)(() => Progression(pct))); return; }
        barre.Value = Math.Max(0, Math.Min(100, pct));
    }
    static void VerrouillerUI(bool pendant)
    {
        if (form.InvokeRequired) { form.Invoke((Action)(() => VerrouillerUI(pendant))); return; }
        btnInstaller.Enabled = !pendant;
        txtDossier.Enabled = !pendant;
        btnParcourir.Enabled = !pendant;
    }

    static void DemarrerInstallation()
    {
        dossierInstall = (txtDossier.Text ?? "").Trim();
        if (dossierInstall.Length == 0)
        {
            MessageBox.Show("Veuillez choisir un dossier d'installation.", TITRE);
            return;
        }
        VerrouillerUI(true);
        journal.Clear();
        Progression(0);
        var t = new Thread(Installer) { IsBackground = true };
        t.SetApartmentState(ApartmentState.STA);
        t.Start();
    }

    static void Installer()
    {
        string zipTmp = null;
        try
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; // TLS 1.2

            Statut("Recherche de la dernière version sur GitHub…");
            Log("Recherche de la dernière version sur github.com/" + REPO + " …");
            string urlAsset = TrouverUrlBundle();
            if (urlAsset == null)
            {
                Echec("Aucun paquet d'installation « complet » n'a été trouvé dans les Releases du dépôt.\r\n\r\n" +
                      "Vérifiez votre connexion Internet. Si le problème persiste, le paquet n'a peut-être " +
                      "pas encore été publié sur GitHub.");
                return;
            }
            Log("Paquet trouvé : " + NomFichierUrl(urlAsset));

            Statut("Téléchargement de l'application…");
            zipTmp = Path.Combine(Path.GetTempPath(), "dentalstock_bundle_" + Guid.NewGuid().ToString("N") + ".zip");
            Telecharger(urlAsset, zipTmp);

            Statut("Installation des fichiers…");
            Log("Dossier d'installation : " + dossierInstall);
            Directory.CreateDirectory(dossierInstall);
            ExtraireZip(zipTmp, dossierInstall);
            Progression(90);

            Statut("Configuration du pare-feu (une autorisation Windows peut apparaître)…");
            ConfigurerParefeu(dossierInstall);

            Statut("Création des raccourcis…");
            CreerRaccourcis(dossierInstall);
            Progression(100);

            Statut("Installation terminée ✓");
            Log("");
            Log("Installation terminée avec succès.");
            Termine();
        }
        catch (UnauthorizedAccessException ex)
        {
            Echec("Accès refusé lors de l'écriture dans le dossier choisi :\r\n" + ex.Message +
                  "\r\n\r\nEssayez le dossier proposé par défaut, ou un dossier où vous avez les droits d'écriture.");
        }
        catch (Exception ex)
        {
            Echec(ex.Message);
        }
        finally
        {
            try { if (zipTmp != null && File.Exists(zipTmp)) File.Delete(zipTmp); } catch { }
        }
    }

    /// <summary>Interroge l'API GitHub pour trouver l'URL du ZIP "complet".</summary>
    static string TrouverUrlBundle()
    {
        string[] apis =
        {
            "https://api.github.com/repos/" + REPO + "/releases/latest",
            "https://api.github.com/repos/" + REPO + "/releases",
        };
        foreach (string api in apis)
        {
            try
            {
                string json = HttpGetTexte(api);
                MatchCollection ms = Regex.Matches(json, "\"browser_download_url\"\\s*:\\s*\"([^\"]+)\"");
                foreach (Match m in ms)
                {
                    string u = m.Groups[1].Value;
                    string nom = NomFichierUrl(u).ToLowerInvariant();
                    if (nom.Contains(ASSET_MOTCLE) && nom.EndsWith(".zip"))
                        return u;
                }
            }
            catch (Exception ex)
            {
                Log("  (info) " + ex.Message);
            }
        }
        return null;
    }

    static string NomFichierUrl(string url)
    {
        int i = url.LastIndexOf('/');
        return i >= 0 ? url.Substring(i + 1) : url;
    }

    static string HttpGetTexte(string url)
    {
        var req = (HttpWebRequest)WebRequest.Create(url);
        req.UserAgent = "DentalStock-Installateur";   // generique, aucune donnee personnelle
        req.Accept = "application/vnd.github+json";
        req.Timeout = 30000;
        using (var resp = (HttpWebResponse)req.GetResponse())
        using (var sr = new StreamReader(resp.GetResponseStream()))
            return sr.ReadToEnd();
    }

    static void Telecharger(string url, string cheminFichier)
    {
        var req = (HttpWebRequest)WebRequest.Create(url);
        req.UserAgent = "DentalStock-Installateur";
        req.Timeout = 60000;
        req.ReadWriteTimeout = 120000;
        using (var resp = (HttpWebResponse)req.GetResponse())
        {
            long total = resp.ContentLength;
            using (var input = resp.GetResponseStream())
            using (var output = new FileStream(cheminFichier, FileMode.Create, FileAccess.Write, FileShare.None))
            {
                byte[] buf = new byte[81920];
                long lu = 0, dernierLog = 0;
                int n, dernierPct = -1;
                while ((n = input.Read(buf, 0, buf.Length)) > 0)
                {
                    output.Write(buf, 0, n);
                    lu += n;
                    if (total > 0)
                    {
                        int pct = (int)(lu * 80 / total); // 0..80 pendant le telechargement
                        if (pct != dernierPct) { Progression(pct); dernierPct = pct; }
                    }
                    if (lu - dernierLog >= 2 * 1024 * 1024)
                    {
                        dernierLog = lu;
                        Log("  " + Mo(lu) + (total > 0 ? " / " + Mo(total) : "") + " téléchargés");
                    }
                }
                Log("  Téléchargement terminé (" + Mo(lu) + ").");
            }
        }
    }

    static string Mo(long octets) { return (octets / 1024.0 / 1024.0).ToString("0.0") + " Mo"; }

    /// <summary>Extrait le ZIP dans dest en écrasant, mais sans jamais toucher à une base stock.db déjà présente.</summary>
    static void ExtraireZip(string zip, string dest)
    {
        char sep = Path.DirectorySeparatorChar;
        using (ZipArchive archive = ZipFile.OpenRead(zip))
        {
            foreach (ZipArchiveEntry entry in archive.Entries)
            {
                string full = entry.FullName;
                string cible = Path.Combine(dest, full.Replace('/', sep).Replace('\\', sep));

                // Entree de dossier : le nom se termine par un separateur, qui peut
                // etre '/' ou '\' selon l'outil de compression (Compress-Archive de
                // PowerShell utilise '\'). On cree le dossier et on passe.
                if (full.EndsWith("/") || full.EndsWith("\\"))
                {
                    Directory.CreateDirectory(cible);
                    continue;
                }
                string dossierParent = Path.GetDirectoryName(cible);
                if (!string.IsNullOrEmpty(dossierParent)) Directory.CreateDirectory(dossierParent);

                if (string.Equals(Path.GetFileName(cible), "stock.db", StringComparison.OrdinalIgnoreCase)
                    && File.Exists(cible))
                {
                    Log("  (base de données existante conservée : stock.db)");
                    continue;
                }
                entry.ExtractToFile(cible, true);
            }
        }
        Log("  Fichiers installés.");
    }

    static void ConfigurerParefeu(string racine)
    {
        string prog = Path.Combine(racine, "python_embed", "pythonw.exe");
        string args =
            "/c netsh advfirewall firewall delete rule name=\"" + REGLE_PAREFEU + "\" >nul 2>&1 & " +
            "netsh advfirewall firewall add rule name=\"" + REGLE_PAREFEU + "\" dir=in action=allow " +
            "program=\"" + prog + "\" protocol=TCP localport=" + PORT + " enable=yes profile=any";
        try
        {
            var psi = new ProcessStartInfo
            {
                FileName = "cmd.exe",
                Arguments = args,
                UseShellExecute = true,
                Verb = "runas",                         // declenche l'elevation (UAC)
                WindowStyle = ProcessWindowStyle.Hidden,
            };
            using (var p = Process.Start(psi)) { p.WaitForExit(); }
            Log("  Règle de pare-feu configurée (TCP " + PORT + ").");
        }
        catch (Exception ex)
        {
            Log("  (!) Pare-feu non configuré : " + ex.Message);
            Log("      L'accès depuis les tablettes peut être bloqué. Vous pourrez");
            Log("      relancer « configurer_parefeu.bat » dans le dossier d'installation.");
        }
    }

    static void CreerRaccourcis(string racine)
    {
        string exe = Path.Combine(racine, "DentalStock.exe");
        string vbs = Path.Combine(racine, "lancer_dentalstock.vbs");
        string ico = Path.Combine(racine, "dentalstock.ico");

        if (File.Exists(exe) && CreerRaccourci("Desktop", "DentalStock.lnk", exe, racine, ico, "Ouvrir DentalStock"))
            Log("  Raccourci « DentalStock » créé sur le Bureau.");
        else
            Log("  (!) Raccourci Bureau non créé.");

        if (File.Exists(vbs) && CreerRaccourci("Startup", "DentalStock.lnk", vbs, racine, ico, "Démarrage automatique de DentalStock"))
            Log("  Démarrage automatique activé (désactivable dans Réglages).");
        else
            Log("  (!) Démarrage automatique non configuré.");
    }

    static bool CreerRaccourci(string dossierSpecial, string nomLnk, string cible,
                               string dossierTravail, string icone, string description)
    {
        try
        {
            string iconLine = File.Exists(icone) ? "$s.IconLocation=" + Q(icone) + ";" : "";
            string ps =
                "$d=[Environment]::GetFolderPath('" + dossierSpecial + "');" +
                "$w=New-Object -ComObject WScript.Shell;" +
                "$s=$w.CreateShortcut((Join-Path $d '" + nomLnk + "'));" +
                "$s.TargetPath=" + Q(cible) + ";" +
                "$s.WorkingDirectory=" + Q(dossierTravail) + ";" +
                iconLine +
                "$s.Description=" + Q(description) + ";" +
                "$s.Save()";
            var psi = new ProcessStartInfo
            {
                FileName = "powershell.exe",
                Arguments = "-NoProfile -ExecutionPolicy Bypass -Command \"" + ps + "\"",
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            using (var p = Process.Start(psi)) { p.WaitForExit(); return p.ExitCode == 0; }
        }
        catch { return false; }
    }

    static string Q(string valeur) { return "'" + (valeur ?? "").Replace("'", "''") + "'"; }

    static void LancerApp()
    {
        try
        {
            string exe = Path.Combine(dossierInstall, "DentalStock.exe");
            if (File.Exists(exe))
                Process.Start(new ProcessStartInfo(exe) { UseShellExecute = true, WorkingDirectory = dossierInstall });
            form.Close();
        }
        catch (Exception ex)
        {
            MessageBox.Show("Impossible de lancer DentalStock : " + ex.Message, TITRE);
        }
    }

    static void Termine()
    {
        if (form.InvokeRequired) { form.Invoke((Action)Termine); return; }
        btnInstaller.Visible = false;
        btnLancer.Visible = true;
        VerrouillerUI(false);
    }

    static void Echec(string msg)
    {
        Log("");
        Log("ÉCHEC : " + msg);
        Statut("Échec de l'installation.");
        VerrouillerUI(false);
        if (form.InvokeRequired) form.Invoke((Action)(() =>
            MessageBox.Show(msg, TITRE, MessageBoxButtons.OK, MessageBoxIcon.Error)));
        else
            MessageBox.Show(msg, TITRE, MessageBoxButtons.OK, MessageBoxIcon.Error);
    }
}
