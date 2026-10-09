#!/usr/bin/env python3
"""
Extrae la lista de infiltrados del PDF 'Identificac-gral-grabaciones.pdf'.
Los infiltrados aparecen marcados con ~Codigo = Nombre = Valor~
El valor entre ~ no es su edad real (es un código: letra o número falso).
"""

import re
import json
import sys
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    print("Instala pdfplumber: pip install pdfplumber")
    sys.exit(1)

PDF_PATH = Path(__file__).parent.parent / "Identificac-gral-grabaciones.pdf"
OUTPUT_PATH = Path(__file__).parent.parent / "DTset_organizado" / "infiltrados.json"

# Regex para detectar: ~C = Nombre = Valor~
# Permite espacios alrededor de =, y valor puede tener espacios
PATTERN = re.compile(r'~([A-Z])\s*=\s*([^=]+?)\s*=\s*([^~]+?)~')

def normalizar_nombre(nombre: str) -> str:
    """Normaliza nombre para comparaciones: lower, sin acentos, solo alfanumérico."""
    import unicodedata
    nombre = nombre.strip()
    nombre = unicodedata.normalize('NFD', nombre)
    nombre = ''.join(c for c in nombre if unicodedata.category(c) != 'Mn')
    return nombre.lower().replace(' ', '')

def parse_pdf(pdf_path: Path) -> dict:
    """Extrae todos los infiltrados del PDF."""
    infiltrados = []
    grabacion_actual = None
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if not text:
                continue
            
            # Detectar cambio de grabación (GBxxx / TCxxx / GCxxx / GDxxx)
            grab_matches = re.findall(r'\b(G[BCD]?\d+[a-z]?)\b', text)
            if grab_matches:
                grabacion_actual = grab_matches[-1]
            
            # Buscar infiltrados en esta página
            for match in PATTERN.finditer(text):
                codigo, nombre, valor = match.groups()
                nombre = nombre.strip()
                valor = valor.strip()
                
                infiltrados.append({
                    "codigo": codigo,
                    "nombre": nombre,
                    "nombre_norm": normalizar_nombre(nombre),
                    "valor_pdf": valor,
                    "pagina": page_num,
                    "grabacion": grabacion_actual
                })
    
    # Deduplicar por (codigo, nombre_norm, valor_pdf)
    vistos = set()
    unicos = []
    for inf in infiltrados:
        key = (inf["codigo"], inf["nombre_norm"], inf["valor_pdf"])
        if key not in vistos:
            vistos.add(key)
            unicos.append(inf)
    
    return {"infiltrados": unicos}

def main():
    if not PDF_PATH.exists():
        print(f"ERROR: No existe {PDF_PATH}")
        sys.exit(1)
    
    print(f"Parseando {PDF_PATH}...")
    data = parse_pdf(PDF_PATH)
    
    # Guardar JSON
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"OK: {len(data['infiltrados'])} infiltrados extraidos -> {OUTPUT_PATH}")
    for inf in data['infiltrados']:
        print(f"  ~{inf['codigo']} = {inf['nombre']} = {inf['valor_pdf']}~ (pag {inf['pagina']}, grab {inf['grabacion']})")

if __name__ == "__main__":
    main()