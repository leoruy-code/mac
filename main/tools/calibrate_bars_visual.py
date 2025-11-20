#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Calibração VISUAL das barras de vida/mana
Mostra a captura atual e permite ajustar regiões manualmente
"""

import numpy as np
from PIL import ImageGrab, Image, ImageDraw, ImageFont
import json
from pathlib import Path

# Região atual
VIDA_REGION = (1215, 282, 91, 7)
MANA_REGION = (1214, 294, 89, 10)

def capture_and_mark_bars():
    """Captura área maior e marca as barras atuais"""
    
    # Área ampla para contexto (200x200 ao redor das barras)
    x_min = min(VIDA_REGION[0], MANA_REGION[0]) - 20
    y_min = VIDA_REGION[1] - 20
    width = 150
    height = 80
    
    img = ImageGrab.grab(bbox=(x_min, y_min, x_min + width, y_min + height))
    
    # Desenha retângulos nas barras
    draw = ImageDraw.Draw(img)
    
    # VIDA (vermelho)
    vida_x = VIDA_REGION[0] - x_min
    vida_y = VIDA_REGION[1] - y_min
    vida_w = VIDA_REGION[2]
    vida_h = VIDA_REGION[3]
    draw.rectangle(
        [vida_x, vida_y, vida_x + vida_w, vida_y + vida_h],
        outline='red',
        width=2
    )
    draw.text((vida_x, vida_y - 10), "VIDA", fill='red')
    
    # MANA (azul)
    mana_x = MANA_REGION[0] - x_min
    mana_y = MANA_REGION[1] - y_min
    mana_w = MANA_REGION[2]
    mana_h = MANA_REGION[3]
    draw.rectangle(
        [mana_x, mana_y, mana_x + mana_w, mana_y + mana_h],
        outline='blue',
        width=2
    )
    draw.text((mana_x, mana_y - 10), "MANA", fill='blue')
    
    # Salva com marcações
    out_path = Path(__file__).parent / "barras_marcadas.png"
    img.save(out_path)
    print(f"✅ Imagem salva: {out_path}")
    print(f"   Região capturada: ({x_min}, {y_min}, {width}, {height})")
    print(f"\n📍 VIDA: x={vida_x}, y={vida_y}, w={vida_w}, h={vida_h}")
    print(f"📍 MANA: x={mana_x}, y={mana_y}, w={mana_w}, h={mana_h}")
    
    # Também captura as barras individuais
    vida_img = ImageGrab.grab(bbox=(
        VIDA_REGION[0],
        VIDA_REGION[1],
        VIDA_REGION[0] + VIDA_REGION[2],
        VIDA_REGION[1] + VIDA_REGION[3]
    ))
    vida_path = Path(__file__).parent / "vida_raw.png"
    vida_img.save(vida_path)
    print(f"\n💾 VIDA raw: {vida_path}")
    
    mana_img = ImageGrab.grab(bbox=(
        MANA_REGION[0],
        MANA_REGION[1],
        MANA_REGION[0] + MANA_REGION[2],
        MANA_REGION[1] + MANA_REGION[3]
    ))
    mana_path = Path(__file__).parent / "mana_raw.png"
    mana_img.save(mana_path)
    print(f"💾 MANA raw: {mana_path}")
    
    # Amplia barras 10x para visualização
    vida_large = vida_img.resize(
        (VIDA_REGION[2] * 10, VIDA_REGION[3] * 10),
        Image.Resampling.NEAREST
    )
    vida_large.save(Path(__file__).parent / "vida_10x.png")
    
    mana_large = mana_img.resize(
        (MANA_REGION[2] * 10, MANA_REGION[3] * 10),
        Image.Resampling.NEAREST
    )
    mana_large.save(Path(__file__).parent / "mana_10x.png")
    
    print(f"\n🔍 Imagens ampliadas 10x:")
    print(f"   vida_10x.png - {VIDA_REGION[2]*10}x{VIDA_REGION[3]*10}px")
    print(f"   mana_10x.png - {MANA_REGION[2]*10}x{MANA_REGION[3]*10}px")
    
    # Análise pixel por pixel
    print(f"\n{'='*60}")
    print("ANÁLISE PIXEL-A-PIXEL - VIDA")
    print(f"{'='*60}")
    vida_arr = np.array(vida_img)
    for y in range(vida_arr.shape[0]):
        print(f"Linha y={y}:")
        for x in range(min(10, vida_arr.shape[1])):  # Primeiros 10 pixels
            r, g, b = vida_arr[y, x, :3]
            print(f"  x={x}: RGB({r:3d}, {g:3d}, {b:3d})", end="")
            if (r > 100 and g < 100 and b < 100):
                print(" <- VERMELHO", end="")
            elif (r > 200 and g > 200 and b > 200):
                print(" <- BRANCO", end="")
            elif (r < 80 and g < 80 and b < 80):
                print(" <- PRETO/VAZIO", end="")
            print()
    
    print(f"\n{'='*60}")
    print("ANÁLISE PIXEL-A-PIXEL - MANA")
    print(f"{'='*60}")
    mana_arr = np.array(mana_img)
    for y in range(mana_arr.shape[0]):
        print(f"Linha y={y}:")
        for x in range(min(10, mana_arr.shape[1])):  # Primeiros 10 pixels
            r, g, b = mana_arr[y, x, :3]
            print(f"  x={x}: RGB({r:3d}, {g:3d}, {b:3d})", end="")
            if (b > 100 and r < 100 and g < 100):
                print(" <- AZUL", end="")
            elif (r > 200 and g > 200 and b > 200):
                print(" <- BRANCO", end="")
            elif (r < 80 and g < 80 and b < 80):
                print(" <- PRETO/VAZIO", end="")
            print()

if __name__ == "__main__":
    print("📸 CALIBRAÇÃO VISUAL DAS BARRAS")
    print("Capturando em 3 segundos...")
    import time
    time.sleep(3)
    capture_and_mark_bars()
    print("\n✅ Verifique as imagens salvas em tools/")
    print("   - barras_marcadas.png: Visão geral com retângulos")
    print("   - vida_raw.png / mana_raw.png: Barras capturadas")
    print("   - vida_10x.png / mana_10x.png: Ampliadas 10x (fácil ver pixels)")
