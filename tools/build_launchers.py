"""Build both Windows launchers with Pillow and the .NET Framework compiler."""
import os
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
for name in ("imageCapture", "libraryExplorer"):
    camera = name == "imageCapture"
    icon = root / "assets" / (name + ".ico")
    im = Image.new("RGBA", (256, 256))
    d = ImageDraw.Draw(im)
    base = "#0856BD" if camera else "#50299A"
    d.rounded_rectangle((4, 4, 251, 251), 54, base)
    if camera:
        d.polygon([(68, 87), (91, 48), (165, 48), (188, 87)], "white")
        d.rounded_rectangle((28, 76, 228, 205), 22, "white")
        d.ellipse((74, 84, 182, 192), base)
        d.ellipse((93, 103, 163, 173), "#20CDED")
        d.ellipse((105, 111, 124, 130), "white")
        d.ellipse((191, 89, 209, 107), "#FF6040")
    else:
        d.rounded_rectangle((27, 49, 112, 103), 13, "#FFBA38")
        d.rounded_rectangle((27, 71, 229, 204), 15, "#FFBA38")
        d.rounded_rectangle((44, 88, 212, 184), 8, "white")
        d.rounded_rectangle((22, 111, 234, 207), 14, "#FFDA63")
        d.line((166, 162, 213, 209), base, 30)
        d.ellipse((84, 79, 184, 179), "white", base, 17)
        d.line((165, 160, 213, 208), base, 21)
    im.save(icon, sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
    subprocess.run([compiler, "/nologo", "/optimize+", f"/win32icon:{icon}",
                    f"/out:{root / name}.exe", root / "tools/Launcher.cs"], check=True)
