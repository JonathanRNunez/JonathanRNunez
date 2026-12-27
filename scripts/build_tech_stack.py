import concurrent.futures
import json
import re
import time
import tempfile
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
Q = lambda name: f"{{{NS}}}{name}"
BASE = "https://raw.githubusercontent.com/devicons/devicon/master/"
SIMPLE = "https://cdn.jsdelivr.net/npm/simple-icons@14.0.0/icons/"

# Display name, Devicon name, Simple Icons fallback, fallback color.
ITEMS = [
    ("PHP", "php", "", ""), ("Java", "java", "", ""),
    ("Python", "python", "", ""), ("SQL", "", "", ""),
    ("JavaScript", "javascript", "", ""), ("LaTeX", "latex", "", ""),
    ("HTML", "html5", "", ""), ("CSS", "css3", "", ""),
    ("Bash", "bash", "", ""), ("R", "r", "", ""),
    ("MATLAB MathWorks", "matlab", "", ""),
    ("Wolfram Mathematica", "wolfram", "", ""),
    ("CodeIgniter", "codeigniter", "", ""), ("Laravel", "laravel", "", ""),
    ("Flask", "flask", "", ""), ("FastAPI", "fastapi", "", ""),
    ("Django", "django", "", ""), ("Werkzeug", "", "", ""),
    ("Gunicorn", "", "gunicorn", "#59B77A"), ("Bootstrap", "bootstrap", "", ""),
    ("jQuery", "jquery", "", ""), ("TypeScript", "typescript", "", ""),
    ("Vite", "vitejs", "", ""), ("MySQL", "mysql", "", ""),
    ("Oracle", "oracle", "", ""), ("SQL Server", "microsoftsqlserver", "", ""),
    ("PostgreSQL", "postgresql", "", ""), ("Linux", "linux", "", ""),
    ("Windows Server", "", "", ""), ("Apache", "apache", "", ""),
    ("Docker", "docker", "", ""), ("Git", "git", "", ""),
    ("Bitbucket", "bitbucket", "", ""), ("GitHub", "github", "", ""),
    ("GitLab", "gitlab", "", ""), ("Supabase", "supabase", "", ""),
    ("WinSCP", "", "", ""), ("FileZilla", "filezilla", "", ""),
    ("Jira", "jira", "", ""), ("Confluence", "confluence", "", ""),
    ("Trello", "trello", "", ""), ("Excalidraw", "", "excalidraw", "#A99AFF"),
    ("cPanel", "cpanel", "", ""), ("DirectAdmin", "", "", ""),
    ("phpMyAdmin", "", "phpmyadmin", "#F1A24A"), ("Pencil", "", "", ""),
    ("MySQL Workbench", "mysql", "", ""), ("Mendeley", "", "mendeley", "#E65B66"),
    ("Figma", "figma", "", ""), ("PuTTY", "putty", "", ""),
    ("Vault", "vault", "", ""), ("Proton Pass", "", "", ""),
    ("GitKraken", "gitkraken", "", ""), ("Microsoft Office", "", "", ""),
    ("LibreOffice", "", "libreoffice", "#69BB45"), ("Canva", "canva", "", ""),
    ("GIMP", "gimp", "", ""), ("Obsidian", "", "obsidian", "#A48AFF"),
    ("VirtualBox", "", "virtualbox", "#65A9E8"), ("Semrush", "", "semrush", "#FF7145"),
    ("Google Analytics", "", "googleanalytics", "#F9AB00"),
    ("Google Tag Manager", "", "googletagmanager", "#4285F4"),
    ("GTmetrix", "", "", ""),
    ("VS Code", "vscode", "", ""), ("Postman", "postman", "", ""),
]

def fetch(url):
    import hashlib
    cache = Path(tempfile.gettempdir()) / ("techstack-" + hashlib.sha256(url.encode()).hexdigest())
    if cache.exists():
        return cache.read_bytes()
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=40) as response:
                data = response.read()
            cache.write_bytes(data)
            return data
        except urllib.error.HTTPError as exc:
            if exc.code == 404 or attempt == 5:
                raise
            time.sleep(1 + attempt * 2)
        except Exception:
            if attempt == 5:
                raise
            time.sleep(1 + attempt * 2)

def fallback(name):
    if name == "Windows Server":
        return '<path d="M8 17l29-4v25H8zM41 12l31-5v31H41zM8 42h29v25L8 63zM41 42h31v32l-31-5z" fill="#36A9E8"/>'
    if name == "Werkzeug":
        return '<path d="M15 22l9 36h12l6-23 6 23h12l9-36H57l-4 24-6-24H36l-6 24-4-24z" fill="#E5A15C"/>'
    if name == "WinSCP":
        return '<rect x="8" y="15" width="49" height="39" rx="5" fill="#438ECC"/><rect x="23" y="26" width="49" height="39" rx="5" fill="#87C9F1"/><path d="M29 45h31l-8-8m8 8-8 8" fill="none" stroke="#22578A" stroke-width="5"/>'
    if name == "DirectAdmin":
        return '<circle cx="40" cy="40" r="29" fill="#3B91CC"/><path d="M18 53l14-29 12 29m-21-9h17m5-20h9q15 0 15 15T54 54h-9" fill="none" stroke="white" stroke-width="5"/>'
    if name == "Proton Pass":
        return '<path d="M17 24l23-12 23 12v27L40 68 17 51z" fill="#8265E9"/><path d="M29 36v-5a11 11 0 0 1 22 0v5h4v17H25V36z" fill="#D1C3FF"/><circle cx="40" cy="43" r="4" fill="#8265E9"/>'
    if name == "Microsoft Office":
        return '<path d="M18 20L48 9l15 8v47L48 72 18 60V49l25 8V25l-25 8z" fill="#F35B35"/><path d="M48 9l15 8v47l-15 8z" fill="#C84423"/>'
    if name == "GTmetrix":
        return '<path d="M12 57a29 29 0 1 1 56 0" fill="none" stroke="#5CB6E9" stroke-width="8"/><path d="M40 49l17-23-10 29z" fill="#75C845"/><circle cx="40" cy="51" r="6" fill="#D9E8F2"/>'
    if name == "SQL":
        return '<path d="M16 20c0-9 48-9 48 0v38c0 10-48 10-48 0z" fill="#4A90C8"/><ellipse cx="40" cy="20" rx="24" ry="7" fill="#88C8EF"/><text x="40" y="48" text-anchor="middle" font-family="Arial" font-size="15" font-weight="bold" fill="white">SQL</text>'
    if name == "Pencil":
        return '<path d="M15 60l5-17 34-34 13 13-34 34z" fill="#F6C34D"/><path d="M15 60l5-17 13 13z" fill="#E5B991"/><path d="M15 60l3-9 6 6z" fill="#414B5B"/>'
    initials = {"Werkzeug":"W", "Gunicorn":"G", "WinSCP":"W", "phpMyAdmin":"pMA", "Proton Pass":"P", "Microsoft Office":"O", "LibreOffice":"LO", "VirtualBox":"VB", "Semrush":"S", "GTmetrix":"GT"}
    return f'<rect x="11" y="11" width="58" height="58" rx="13" fill="#526886"/><text x="40" y="49" text-anchor="middle" font-family="Arial" font-size="23" font-weight="bold" fill="white">{initials.get(name,"W")}</text>'

def load_icon(item, catalog):
    name, dev, simple, color = item
    if dev and dev in catalog:
        versions = catalog[dev]["versions"]["svg"]
        variant = next((v for v in ("original", "plain", "line") if v in versions), None)
        if variant:
            try:
                raw = fetch(f"{BASE}icons/{dev}/{dev}-{variant}.svg").decode("utf-8")
                icon = ET.fromstring(raw)
                if not icon.get("viewBox"):
                    icon.set("viewBox", f"0 0 {icon.get('width','128')} {icon.get('height','128')}")
                if variant == "plain":
                    palette = catalog[dev].get("color", "FFFFFF")
                    for el in icon.iter():
                        if el.tag in (Q("path"), Q("polygon"), Q("circle"), Q("rect")) and not el.get("fill"):
                            el.set("fill", "#" + palette)
                return icon, variant
            except Exception as exc:
                print(name, "Devicon:", str(exc))
    if simple:
        try:
            icon = ET.fromstring(fetch(SIMPLE + simple + ".svg"))
            for el in icon.iter():
                if el.tag == Q("path"):
                    el.set("fill", color)
            return icon, "simple"
        except Exception as exc:
            print(name, "Simple Icons:", str(exc))
    return ET.fromstring(f'<svg xmlns="{NS}" viewBox="0 0 80 80">{fallback(name)}</svg>'), "custom"

def prefix_ids(icon, prefix):
    ids = {el.get("id"): prefix + el.get("id") for el in icon.iter() if el.get("id")}
    for el in icon.iter():
        for key, value in list(el.attrib.items()):
            if key == "id":
                el.set(key, ids[value])
            else:
                for old, new in ids.items():
                    value = value.replace(f"url(#{old})", f"url(#{new})")
                    if value == "#" + old:
                        value = "#" + new
                el.set(key, value)

def main():
    catalog = {v["name"]: v for v in json.loads(fetch(BASE + "devicon.json"))}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        icons = list(pool.map(lambda item: load_icon(item, catalog), ITEMS))
    cols, cell_w, cell_h = 6, 96, 100
    height = ((len(ITEMS) + cols - 1) // cols) * cell_h + 4
    root = ET.Element(Q("svg"), {"width":"576", "height":str(height), "viewBox":f"0 0 576 {height}", "fill":"none"})
    for i, ((name, *_), (icon, kind)) in enumerate(zip(ITEMS, icons)):
        x, y = (i % cols) * cell_w + 48, (i // cols) * cell_h + 8
        group = ET.SubElement(root, Q("g"), {"transform":f"translate({x-26}, {y})"})
        tile = "#E8EDF3" if name in {"Flask", "GitHub", "LaTeX", "Linux", "Werkzeug"} else "#242938"
        ET.SubElement(group, Q("rect"), {"width":"52", "height":"52", "rx":"12", "fill":tile})
        prefix_ids(icon, f"logo{i}_")
        icon.attrib.update({"x":"7", "y":"7", "width":"38", "height":"38"})
        group.append(icon)
        words = name.split()
        lines = [name]
        if len(name) > 12 and len(words) > 1:
            split = min(range(1, len(words)), key=lambda j: abs(len(" ".join(words[:j])) - len(" ".join(words[j:]))))
            lines = [" ".join(words[:split]), " ".join(words[split:])]
        label = ET.SubElement(root, Q("text"), {"x":str(x), "y":str(y+69), "text-anchor":"middle",
            "font-family":"'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif",
            "font-size":"12", "font-weight":"600", "fill":"#cbd5e1"})
        for n, line in enumerate(lines):
            ET.SubElement(label, Q("tspan"), {"x":str(x), "dy":"0" if n == 0 else "14"}).text = line
        print(name, kind)
    ET.indent(root, space="  ")
    output = Path("assets/tech-stack-labeled.svg")
    output.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")
    ET.parse(output)
    print(f"Created {output} with {len(ITEMS)} logos")

if __name__ == "__main__":
    main()
