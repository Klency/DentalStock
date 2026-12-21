// ============================================================
//  Installation DentalStock.exe  -  Installateur premier demarrage
// ============================================================
//
//  A lancer UNE SEULE FOIS sur un nouveau PC. Enchaine les etapes :
//    1. Installation d'un Python autonome (python_embed\) si absent
//       -> reutilise setup_python_embed.bat (telecharge ~30 Mo)
//    2. Autorisation du pare-feu Windows sur le port 5000
//       -> reutilise configurer_parefeu.bat (demande les droits admin)
//    3. Creation d'un raccourci "DentalStock" sur le Bureau
//
//  C'est un vrai .exe avec une icone, facile a reperer pour le client.
//  La logique reste dans les .bat existants (deja eprouves) : cet exe
//  ne fait que les orchestrer proprement et afficher la progression.
//
//  Compilation : voir deploiement\sources_exe\compiler_exe.bat
//  (cible exe = application console, le client voit la progression).
// ============================================================
using System;
using System.Diagnostics;
using System.IO;

class DentalStockInstallateur
{
    static int Main()
    {
        // Le dossier de l'exe est la racine du projet.
        string racine = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        Console.Title = "Installation de DentalStock";

        Banniere();

        string pythonwEmbed = Path.Combine(racine, "python_embed", "pythonw.exe");
        string setupBat     = Path.Combine(racine, "setup_python_embed.bat");
        string parefeuBat   = Path.Combine(racine, "configurer_parefeu.bat");
        string lanceurExe   = Path.Combine(racine, "DentalStock.exe");
        string lanceurVbs   = Path.Combine(racine, "lancer_dentalstock.vbs");
        string icone        = Path.Combine(racine, "dentalstock.ico");

        // --- Etape 1 : Python autonome ---
        Console.WriteLine("[ETAPE 1/4]  Installation du moteur Python");
        Console.WriteLine("---------------------------------------------------");
        if (File.Exists(pythonwEmbed))
        {
            Console.WriteLine("  Python est deja installe (python_embed). Etape ignoree.\n");
        }
        else if (File.Exists(setupBat))
        {
            Console.WriteLine("  Telechargement et installation de Python autonome.");
            Console.WriteLine("  (Une connexion Internet est necessaire, ~30 Mo.)\n");
            int rc = LancerEtAttendre(setupBat, "", racine, false);
            if (!File.Exists(pythonwEmbed))
            {
                Erreur("L'installation de Python a echoue (python_embed\\pythonw.exe absent).\n" +
                       "  Verifiez votre connexion Internet puis relancez l'installation.");
                return Fin(1);
            }
            Console.WriteLine("\n  Python installe avec succes.\n");
        }
        else
        {
            Erreur("Fichier introuvable : setup_python_embed.bat\n" +
                   "  Le dossier DentalStock semble incomplet.");
            return Fin(1);
        }

        // --- Etape 2 : Pare-feu ---
        Console.WriteLine("[ETAPE 2/4]  Autorisation du pare-feu Windows");
        Console.WriteLine("---------------------------------------------------");
        if (File.Exists(parefeuBat))
        {
            Console.WriteLine("  Ouverture du port 5000 pour le reseau local.");
            Console.WriteLine("  Une fenetre de securite Windows (UAC) va apparaitre :");
            Console.WriteLine("  cliquez sur \"Oui\" pour autoriser.\n");
            LancerEtAttendre(parefeuBat, "", racine, false);
            Console.WriteLine("  Etape pare-feu terminee.\n");
        }
        else
        {
            Console.WriteLine("  (configurer_parefeu.bat introuvable : etape ignoree.)\n");
        }

        // --- Etape 3 : Raccourci Bureau (pointe vers DentalStock.exe) ---
        Console.WriteLine("[ETAPE 3/4]  Raccourci sur le Bureau");
        Console.WriteLine("---------------------------------------------------");
        if (File.Exists(lanceurExe))
        {
            if (CreerRaccourci("Desktop", "DentalStock.lnk", lanceurExe, racine, icone, "Ouvrir DentalStock"))
                Console.WriteLine("  Raccourci \"DentalStock\" cree sur le Bureau.\n");
            else
                Console.WriteLine("  (Impossible de creer le raccourci automatiquement.)\n");
        }
        else
        {
            Console.WriteLine("  DentalStock.exe introuvable a cote de cet installateur :");
            Console.WriteLine("  le raccourci ne peut pas etre cree.\n");
        }

        // --- Etape 4 : Demarrage automatique (raccourci dans shell:startup) ---
        // Pointe vers lancer_dentalstock.vbs : demarrage SILENCIEUX au boot,
        // sans ouvrir de navigateur (contrairement a DentalStock.exe).
        Console.WriteLine("[ETAPE 4/4]  Demarrage automatique a l'ouverture de session");
        Console.WriteLine("---------------------------------------------------");
        if (File.Exists(lanceurVbs))
        {
            if (CreerRaccourci("Startup", "DentalStock.lnk", lanceurVbs, racine, icone, "Demarrage automatique de DentalStock"))
            {
                Console.WriteLine("  Active : DentalStock se lancera tout seul au demarrage du PC.");
                Console.WriteLine("  (Desactivable depuis l'app : Reglages > Parametres > Demarrage.)\n");
            }
            else
            {
                Console.WriteLine("  (Impossible de configurer le demarrage automatique.)");
                Console.WriteLine("  Vous pourrez l'activer depuis l'app : Reglages > Parametres.\n");
            }
        }
        else
        {
            Console.WriteLine("  lancer_dentalstock.vbs introuvable : etape ignoree.\n");
        }

        // --- Fin ---
        Console.WriteLine("===================================================");
        Console.WriteLine(" INSTALLATION TERMINEE");
        Console.WriteLine("===================================================");
        Console.WriteLine();
        Console.WriteLine("  Pour utiliser DentalStock au quotidien :");
        Console.WriteLine("    - double-cliquez sur l'icone \"DentalStock\" du Bureau");
        Console.WriteLine("    - ou sur \"DentalStock.exe\" dans ce dossier.");
        Console.WriteLine();
        Console.WriteLine("  Tablettes / autres PC du cabinet : ouvrez le navigateur");
        Console.WriteLine("  sur l'adresse affichee par l'icone (clic droit sur");
        Console.WriteLine("  l'icone bleue en bas a droite > \"Copier l'adresse LAN\").");
        Console.WriteLine();
        return Fin(0);
    }

    // --------------------------------------------------------

    static void Banniere()
    {
        Console.WriteLine();
        Console.WriteLine("===================================================");
        Console.WriteLine("   INSTALLATION DE DENTALSTOCK");
        Console.WriteLine("   Gestion de stock du cabinet dentaire");
        Console.WriteLine("===================================================");
        Console.WriteLine();
        Console.WriteLine("  Cet assistant va preparer DentalStock sur ce PC.");
        Console.WriteLine("  Cela ne prend que quelques minutes.");
        Console.WriteLine();
    }

    /// <summary>Lance un .bat et attend la fin. Retourne le code de sortie.</summary>
    static int LancerEtAttendre(string fichier, string args, string dossier, bool sansFenetre)
    {
        try
        {
            var psi = new ProcessStartInfo
            {
                FileName         = "cmd.exe",
                Arguments        = "/c \"\"" + fichier + "\" " + args + "\"",
                WorkingDirectory = dossier,
                UseShellExecute  = false,
                CreateNoWindow   = sansFenetre,
            };
            using (Process p = Process.Start(psi))
            {
                p.WaitForExit();
                return p.ExitCode;
            }
        }
        catch (Exception ex)
        {
            Erreur("Echec de l'execution de " + Path.GetFileName(fichier) + " : " + ex.Message);
            return -1;
        }
    }

    /// <summary>
    /// Cree un raccourci .lnk dans un dossier special (ex. "Desktop", "Startup")
    /// via PowerShell + COM WScript.Shell.
    /// </summary>
    static bool CreerRaccourci(string dossierSpecial, string nomLnk, string cible,
                               string dossierTravail, string icone, string description)
    {
        try
        {
            string iconLine = File.Exists(icone)
                ? "$s.IconLocation=" + Q(icone) + ";"
                : "";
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
                FileName        = "powershell.exe",
                Arguments       = "-NoProfile -ExecutionPolicy Bypass -Command \"" + ps + "\"",
                UseShellExecute = false,
                CreateNoWindow  = true,
            };
            using (Process p = Process.Start(psi))
            {
                p.WaitForExit();
                return p.ExitCode == 0;
            }
        }
        catch
        {
            return false;
        }
    }

    /// <summary>Encadre une valeur en guillemets simples PowerShell (echappe les ').</summary>
    static string Q(string valeur)
    {
        return "'" + (valeur ?? "").Replace("'", "''") + "'";
    }

    static void Erreur(string msg)
    {
        Console.WriteLine();
        Console.WriteLine("  ERREUR : " + msg);
        Console.WriteLine();
    }

    static int Fin(int code)
    {
        Console.WriteLine("Appuyez sur une touche pour fermer cette fenetre...");
        try { Console.ReadKey(true); } catch { }
        return code;
    }
}
