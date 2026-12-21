// ============================================================
//  DentalStock.exe  -  Lanceur convivial pour le client final
// ============================================================
//
//  Double-clic => demarre l'application en silence (icone dans la
//  zone de notification) puis ouvre le navigateur sur le stock.
//
//  Ne contient AUCUNE logique metier : c'est un simple lanceur qui
//  fait la meme chose que lancer_dentalstock.vbs, mais sous la forme
//  d'un vrai .exe avec une icone, facile a comprendre pour le client.
//
//  Recherche pythonw.exe dans python_embed\ (prioritaire) puis dans
//  venv\Scripts\, exactement comme le reste du projet.
//
//  Compilation : voir deploiement\sources_exe\compiler_exe.bat
//  (cible winexe = pas de fenetre console).
// ============================================================
using System;
using System.Diagnostics;
using System.IO;
using System.Net.Sockets;
using System.Threading;
using System.Windows.Forms;

class DentalStockLanceur
{
    const int PORT = 5000;
    const string TITRE = "DentalStock";

    [STAThread]
    static int Main()
    {
        // Le dossier de l'exe est la racine du projet (l'exe vit a cote
        // de tray.py, python_embed\, etc.).
        string racine = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');

        string pyEmbed = Path.Combine(racine, "python_embed", "pythonw.exe");
        string pyVenv  = Path.Combine(racine, "venv", "Scripts", "pythonw.exe");
        string trayPy  = Path.Combine(racine, "tray.py");

        string pythonw = File.Exists(pyEmbed) ? pyEmbed
                       : File.Exists(pyVenv)  ? pyVenv
                       : null;

        if (pythonw == null)
        {
            MessageBox.Show(
                "Python n'est pas encore installe pour DentalStock.\n\n" +
                "Veuillez d'abord lancer une seule fois :\n" +
                "  \"Installation DentalStock\"\n\n" +
                "(qui se trouve dans le meme dossier que ce fichier).",
                TITRE, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }

        if (!File.Exists(trayPy))
        {
            MessageBox.Show(
                "Fichier introuvable : tray.py\n\nDossier analyse :\n" + racine +
                "\n\nLe dossier DentalStock semble incomplet.",
                TITRE, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 2;
        }

        // Deja demarre ? (le port repond) => on ouvre juste le navigateur.
        if (PortRepond(PORT))
        {
            OuvrirNavigateur();
            return 0;
        }

        // Demarrage silencieux de l'application (aucune fenetre noire).
        try
        {
            var psi = new ProcessStartInfo
            {
                FileName        = pythonw,
                Arguments       = "\"" + trayPy + "\"",
                WorkingDirectory = racine,
                UseShellExecute = false,
                CreateNoWindow  = true,
            };
            Process.Start(psi);
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                "Echec du demarrage de DentalStock :\n\n" + ex.Message +
                "\n\nConsultez lancer.log et tray.log dans le dossier de l'application.",
                TITRE, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 3;
        }

        // On attend que le serveur reponde (max ~12 s) puis on ouvre le navigateur.
        for (int i = 0; i < 24; i++)
        {
            if (PortRepond(PORT)) { OuvrirNavigateur(); return 0; }
            Thread.Sleep(500);
        }

        // Le port n'a pas repondu : on previent discretement l'utilisateur.
        MessageBox.Show(
            "DentalStock a ete lance mais le service n'a pas repondu dans le delai prevu.\n\n" +
            "Patientez quelques secondes puis ouvrez :\n  http://localhost:5000\n\n" +
            "En cas de probleme, consultez tray.log et lancer.log.",
            TITRE, MessageBoxButtons.OK, MessageBoxIcon.Information);
        return 0;
    }

    /// <summary>Teste si le port local repond (= application demarree).</summary>
    static bool PortRepond(int port)
    {
        try
        {
            using (var client = new TcpClient())
            {
                IAsyncResult r = client.BeginConnect("127.0.0.1", port, null, null);
                bool ok = r.AsyncWaitHandle.WaitOne(TimeSpan.FromMilliseconds(400));
                if (ok)
                {
                    client.EndConnect(r);
                    return true;
                }
                return false;
            }
        }
        catch
        {
            return false;
        }
    }

    static void OuvrirNavigateur()
    {
        try
        {
            Process.Start(new ProcessStartInfo("http://localhost:" + PORT)
            {
                UseShellExecute = true,
            });
        }
        catch { /* navigateur indisponible : on ignore */ }
    }
}
