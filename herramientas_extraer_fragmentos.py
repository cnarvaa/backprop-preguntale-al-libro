#!/usr/bin/env python3
"""Extrae fragmentos locales de EPUB sin crear pares ni copiar texto protegido al repo remoto.

Uso:
    python herramientas_extraer_fragmentos.py <carpeta_libros> [--salida <carpeta>]

<carpeta_libros> se recorre con subcarpetas (EPUB sueltos o dentro de .zip).
Por defecto escribe en datos/ junto a este script (ignorada por git).
"""

from pathlib import PurePosixPath
import argparse
import json
import posixpath
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote

try:
    from bs4 import BeautifulSoup
except ImportError:
    raise SystemExit("Instala BeautifulSoup: pip install beautifulsoup4")


FUENTE = None          # carpeta de los libros: se fija en main() desde la línea de comandos
DESTINO_DATOS = Path(__file__).resolve().parent / "datos"
OBVIOS = ("cover", "portada", "contents", "toc", "index", "indice", "credit", "copyright", "dedication", "dedicatoria", "frontmatter", "front matter", "title page", "halftitle", "acknowledg", "preface", "prologue", "prólogo")


def nombre_libro(epub):
    stem = epub.stem
    if stem.lower().endswith(".epub"):
        stem = stem[:-5]
    return stem.replace("_", " ").replace("-", " ").strip()


def contiene_nombre_obvio(texto):
    b = re.sub(r"[^a-z0-9]+", " ", (texto or "").lower()).strip()
    return any(o.replace("_", " ") in b for o in OBVIOS)


def localizar_epubs():
    encontrados = []
    if not FUENTE.exists():
        return encontrados
    archivos = sorted(FUENTE.rglob("*"), key=lambda x: str(x).lower())
    # Un libro = un nombre de archivo. Los EPUB sueltos tienen prioridad; de los .zip solo se
    # extraen los que falten (si no, un .zip con los mismos libros los duplica).
    vistos = set()
    for p in archivos:
        if p.suffix.lower() == ".epub" and p.name.lower() not in vistos:
            vistos.add(p.name.lower())
            encontrados.append(p)
    for p in archivos:
        if p.suffix.lower() != ".zip":
            continue
        try:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    nombre = PurePosixPath(n).name.lower()
                    if nombre.endswith(".epub") and nombre not in vistos:
                        vistos.add(nombre)
                        extra = Path(tempfile.mkdtemp(prefix="epub_zip_"))
                        z.extract(n, extra)
                        encontrados.append(extra / n)
        except zipfile.BadZipFile:
            print(f"OMITIDO {p}: no es un .zip válido", file=sys.stderr)
    return encontrados


def ruta_normal(base, href):
    href = unquote(href).split("#", 1)[0]
    if href.startswith("/"):
        return href.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(base), href))


def leer_epub(epub):
    with zipfile.ZipFile(epub) as z:
        nombres = z.namelist()
        container_name = next((n for n in nombres if n.lower().endswith("meta-inf/container.xml")), None)
        if not container_name:
            return None
        container = BeautifulSoup(z.read(container_name), "xml")
        rootfile = container.find("rootfile")
        if not rootfile or not rootfile.get("full-path"):
            return None
        opf_rel = rootfile["full-path"].replace("\\", "/")
        opf = BeautifulSoup(z.read(opf_rel), "xml")

        titulo = opf.find("dc:title")
        titulo_texto = titulo.get_text(" ", strip=True) if titulo else nombre_libro(epub)

        manifest = {}
        for item in opf.find_all("item"):
            iid = item.get("id")
            href = item.get("href")
            if iid and href:
                manifest[iid] = ruta_normal(opf_rel, href)

        spine = opf.find("spine")
        if not spine:
            return titulo_texto, []
        docs = []
        for itemref in spine.find_all("itemref"):
            if itemref.get("linear", "yes").lower() == "no":
                continue
            rid = itemref.get("idref")
            rel = manifest.get(rid)
            if not rel:
                continue
            matches = [n for n in nombres if n.replace("\\", "/") == rel]
            if not matches:
                continue
            cuerpo = z.read(matches[0])
            s = BeautifulSoup(cuerpo, "html.parser")
            for etiqueta in s.find_all(["script", "style", "nav"]):
                etiqueta.decompose()

            # Cada documento spine que tenga contenido suficiente cuenta como capítulo.
            # No inferir páginas ni capítulo por nombre: sólo elimina front matter obvio.
            elementos = s.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p"])
            bloques = []
            primer_titulo = ""
            for el in elementos:
                txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
                if txt:
                    bloques.append(txt)
                    if not primer_titulo and re.match(r"^h[1-6]$", el.name, re.I):
                        primer_titulo = txt
            texto = "\n".join(bloques)
            palabras = re.findall(r"\b\w+(?:[-']\w+)*\b", texto, re.UNICODE)
            nombre_comb = " ".join([matches[0], primer_titulo])
            if len(palabras) >= 80 and not contiene_nombre_obvio(nombre_comb):
                docs.append((primer_titulo or matches[0], texto))
        return titulo_texto, docs


def dividir_por_parrafos(titulo, capitulo, texto, numid):
    # Respeta párrafos; un párrafo demasiado largo se corta por palabras.
    partes = [re.sub(r"\s+", " ", p).strip() for p in texto.split("\n") if p.strip()]
    fragmentos = []
    actual = []
    actual_n = 0
    for p in partes:
        wp = re.findall(r"\b\w+(?:[-']\w+)*\b", p, re.UNICODE)
        if actual and actual_n + len(wp) > 250:
            fragmentos.append(" ".join(actual).strip())
            actual = [p]
            actual_n = len(wp)
        else:
            actual.append(p)
            actual_n += len(wp)
    if actual:
        fragmentos.append(" ".join(actual).strip())

    # Si un fragmento queda muy corto por corte de párrafos, fusionarlo con el anterior.
    fusionados = []
    for f in fragmentos:
        n = len(re.findall(r"\b\w+(?:[-']\w+)*\b", f, re.UNICODE))
        if fusionados and n < 40:
            fusionados[-1] = fusionados[-1] + "\n" + f
        else:
            fusionados.append(f)

    registros = []
    for orden, f in enumerate(fusionados, 1):
        registros.append({
            "id": f"{numid}-C{capitulo:03d}-{orden:04d}",
            "libro": titulo,
            "capitulo": capitulo,
            "orden": orden,
            "texto": f,
            "split": ""  # se asigna después de conocer todos los capítulos reales
        })
    return registros


def main():
    global FUENTE, DESTINO_DATOS
    parser = argparse.ArgumentParser(description="Extrae fragmentos.jsonl de los EPUB locales (sin generar pares).")
    parser.add_argument("libros", type=Path, help="carpeta con los EPUB (se buscan también en subcarpetas y .zip)")
    parser.add_argument("--salida", type=Path, default=DESTINO_DATOS,
                        help=f"carpeta donde escribir fragmentos.jsonl y capitulos_test.txt (por defecto: {DESTINO_DATOS})")
    args = parser.parse_args()
    if not args.libros.is_dir():
        parser.error(f"no existe la carpeta de libros: {args.libros}")
    FUENTE, DESTINO_DATOS = args.libros, args.salida

    DESTINO_DATOS.mkdir(parents=True, exist_ok=True)
    epubs = localizar_epubs()
    all_records = []
    capitulos_test = []
    print(f"EPUB encontrados: {len(epubs)}")

    for idx, epub in enumerate(epubs, 1):
        try:
            titulo, docs = leer_epub(epub)
        except Exception as e:
            print(f"OMITIDO {epub}: {e}", file=sys.stderr)
            continue
        if not docs:
            print(f"Sin capítulos suficientes: {epub}")
            continue

        numid = f"L{idx:02d}"
        total = len(docs)
        regs_libro = []
        for cap_num, (nombre, texto) in enumerate(docs, 1):
            if cap_num > total - 3:
                split = "test" if cap_num > total - 2 else "val" if cap_num == total - 2 else "train"
            else:
                split = "train"
            # Los últimos 2: test; el anterior: val; resto: train.
            if cap_num >= max(1, total - 1):
                split = "test"
            elif cap_num == total - 2:
                split = "val"
            else:
                split = "train"

            for r in dividir_por_parrafos(titulo, cap_num, texto, numid):
                r["split"] = split
                regs_libro.append(r)
            if split == "test":
                capitulos_test.append(f"{titulo}\t{cap_num}\t{nombre}")
        all_records.extend(regs_libro)

    salida = DESTINO_DATOS / "fragmentos.jsonl"
    with salida.open("w", encoding="utf-8", newline="\n") as f:
        for r in all_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    (DESTINO_DATOS / "capitulos_test.txt").write_text(
        "Fragmentos de prueba por libro y capítulo (solo test):\n" + "\n".join(capitulos_test) + "\n",
        encoding="utf-8",
    )

    # Validación mínima obligatoria antes de informar éxito.
    with salida.open("r", encoding="utf-8") as f:
        validados = [json.loads(line) for line in f if line.strip()]
    assert all(set(r) == {"id", "libro", "capitulo", "orden", "texto", "split"} for r in validados)
    assert all(r["split"] in {"train", "val", "test"} for r in validados)
    print(f"JSONL válido: {len(validados)} fragmentos · {len(capitulos_test)} capítulos test")


if __name__ == "__main__":
    main()
