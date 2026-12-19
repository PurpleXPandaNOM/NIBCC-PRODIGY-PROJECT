"""Package only the local demo sources and documentation."""

import zipfile
from pathlib import Path

files = [
    "server.py",
    "app.py",
    "gemini.py",
    "public/three.min.js",
    "public/forest.js",
    "THREE-LICENSE.txt",
    "social.py",
    "policy.py",
    "learning.py",
    "schema.sql",
    "Start Rooted.cmd",
    "README.md",
    ".env.example",
    "requirements.txt",
    "test_rooted.py",
    "smoke.py",
    "build.py",
    "public/index.html",
    "public/style.css",
    "public/ui.js",
    "public/icons.js",
    "public/garden.js",
]
Path("dist").mkdir(exist_ok=True)
with zipfile.ZipFile("dist/Rooted.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
    for file in files:
        bundle.write(file, "Rooted/" + file)
with zipfile.ZipFile("dist/Rooted.zip") as bundle:
    assert bundle.testzip() is None
print("Verified dist/Rooted.zip")
