using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
using System.Text;
class Setup {
    static string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","NexusFinanzas","0.2.1");
    static void Shortcut(string folder,string name,string args){
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut=shell.CreateShortcut(Path.Combine(folder,name+".lnk"));
        shortcut.TargetPath=Path.Combine(dir,"NexusFinanzas.exe");
        shortcut.WorkingDirectory=dir;
        shortcut.Arguments=args;
        shortcut.Save();
    }
    [STAThread]
    static int Main(string[] args){
        bool test=args.Length==1 && args[0]=="--test";
        if(test)dir=Path.Combine(Path.GetTempPath(),"Nexus-test-"+Guid.NewGuid().ToString("N"));
        try {
            if(!test && MessageBox.Show("Instalar Nexus Finanzas 0.2.1 para este usuario y crear accesos de Inicio y escritorio?\n\n"+dir+"\n\nLa demo usa datos ficticios. No se configura Telegram ni se descarga el modelo de voz.","Nexus Finanzas",MessageBoxButtons.YesNo,MessageBoxIcon.Information)!=DialogResult.Yes)return 0;
            if(Directory.Exists(dir)) throw new IOException("La carpeta ya existe. Si ya instalaste Nexus, utiliza el acceso directo.\n"+dir);
            Directory.CreateDirectory(dir);
            using(Stream s=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
            using(ZipArchive a=new ZipArchive(s,ZipArchiveMode.Read))a.ExtractToDirectory(dir);
            string exe=Path.Combine(dir,"NexusFinanzas.exe");
            if(!File.Exists(exe))throw new IOException("Falta el ejecutable.");
            if(test){
                Process p=Process.Start(exe,"--demo-test");
                if(!p.WaitForExit(30000)||p.ExitCode!=0)return 2;
                return 0;
            }
            Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"Nexus Demo","--demo");
            Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Nexus Finanzas","");
            Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Nexus Demo","--demo");
            if(MessageBox.Show("Instalación completa. ¿Abrir la demo temporal?","Nexus Finanzas",MessageBoxButtons.YesNo)==DialogResult.Yes)Process.Start(exe,"--demo");
            return 0;
        }catch(Exception ex){
            if(!test)MessageBox.Show(ex.Message,"Nexus Finanzas",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
