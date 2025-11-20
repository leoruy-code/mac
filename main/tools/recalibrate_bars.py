#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RECALIBRAÇÃO INTERATIVA DAS BARRAS
Permite ajustar manualmente as coordenadas até capturar APENAS a barra colorida
"""

import numpy as np
from PIL import ImageGrab
import json
from pathlib import Path

def test_region(region, name):
    """Testa uma região e mostra resultado"""
    left, top, width, height = region
    
    print(f"\n{'='*60}")
    print(f"TESTANDO: {name}")
    print(f"Região: ({left}, {top}, {width}, {height})")
    print(f"{'='*60}")
    
    # Captura
    img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
    pixels = np.array(img)[:, :, :3]
    
    # Salva
    img_path = Path(__file__).parent / f"{name.lower()}_test.png"
    img.save(img_path)
    
    # Amplia 10x
    from PIL import Image
    large = img.resize((width * 10, height * 10), Image.Resampling.NEAREST)
    large_path = Path(__file__).parent / f"{name.lower()}_test_10x.png"
    large.save(large_path)
    
    # Estatísticas
    r_vals = pixels[:, :, 0].flatten()
    g_vals = pixels[:, :, 1].flatten()
    b_vals = pixels[:, :, 2].flatten()
    
    print(f"📊 Estatísticas RGB:")
    print(f"   R: min={r_vals.min()}, max={r_vals.max()}, média={r_vals.mean():.1f}")
    print(f"   G: min={g_vals.min()}, max={g_vals.max()}, média={g_vals.mean():.1f}")
    print(f"   B: min={b_vals.min()}, max={b_vals.max()}, média={b_vals.mean():.1f}")
    
    # Verifica se tem BRANCO demais (moldura)
    white_pixels = np.sum((pixels[:, :, 0] > 200) & (pixels[:, :, 1] > 200) & (pixels[:, :, 2] > 200))
    white_pct = (white_pixels / pixels.shape[0] / pixels.shape[1]) * 100
    
    if white_pct > 50:
        print(f"\n⚠️  PROBLEMA: {white_pct:.1f}% pixels BRANCOS!")
        print(f"   Provavelmente pegando MOLDURA, não a barra!")
        print(f"   Ajuste: diminua width/height ou mude x/y")
    elif white_pct > 10:
        print(f"\n⚠️  Atenção: {white_pct:.1f}% pixels brancos (moldura)")
    else:
        print(f"\n✅ OK: {white_pct:.1f}% pixels brancos (normal)")
    
    # Mostra primeiros pixels da linha do meio
    print(f"\n🎨 Pixels da linha do meio (primeiros 15):")
    mid_y = height // 2
    for x in range(min(15, width)):
        r, g, b = pixels[mid_y, x]
        tipo = ""
        if r > 200 and g > 200 and b > 200:
            tipo = "BRANCO"
        elif r > 100 and g < 100 and b < 100:
            tipo = "VERMELHO"
        elif b > 100 and r < 100:
            tipo = "AZUL"
        elif r < 80 and g < 80 and b < 80:
            tipo = "PRETO"
        print(f"   x={x:2d}: RGB({r:3d},{g:3d},{b:3d}) {tipo}")
    
    print(f"\n💾 Salvo em: {img_path}")
    print(f"🔍 Ampliado: {large_path}")
    
    return white_pct < 50  # True se parece OK

def suggest_adjustment(current, name):
    """Sugere ajustes baseados na região atual"""
    left, top, width, height = current
    
    print(f"\n💡 SUGESTÕES DE AJUSTE para {name}:")
    print(f"   Região atual: ({left}, {top}, {width}, {height})")
    print(f"\n   Se tem muito BRANCO (moldura):")
    print(f"   1. Mova para DENTRO: left+2, top+2")
    print(f"   2. Diminua tamanho: width-4, height-2")
    print(f"\n   Exemplos:")
    print(f"   - Mover 2px direita/baixo: ({left+2}, {top+2}, {width}, {height})")
    print(f"   - Menor (sem bordas): ({left+2}, {top+2}, {width-4}, {height-2})")
    print(f"   - Só altura menor: ({left}, {top+1}, {width}, {height-2})")

if __name__ == "__main__":
    print("🔧 RECALIBRAÇÃO INTERATIVA DAS BARRAS")
    print("\nInstruções:")
    print("1. Abra o Tibia com vida em ~60% e mana em ~40%")
    print("2. Este script vai testar as regiões atuais")
    print("3. Se tiver problema, edite os valores abaixo e rode novamente")
    print("\nIniciando em 3 segundos...")
    
    import time
    time.sleep(3)
    
    # REGIÕES AJUSTADAS (movendo para dentro da moldura)
    # Baseado na imagem: vida ~60%, mana ~40%
    VIDA_REGION = (1217, 284, 87, 5)   # Ajustado: +2px direita/baixo, -4px width, -2px height
    MANA_REGION = (1216, 296, 85, 8)   # Ajustado: +2px direita/baixo, -4px width, -2px height
    
    print(f"\n{'='*60}")
    print("TESTANDO REGIÕES ATUAIS")
    print(f"{'='*60}")
    
    vida_ok = test_region(VIDA_REGION, "VIDA")
    mana_ok = test_region(MANA_REGION, "MANA")
    
    if not vida_ok:
        suggest_adjustment(VIDA_REGION, "VIDA")
    
    if not mana_ok:
        suggest_adjustment(MANA_REGION, "MANA")
    
    if vida_ok and mana_ok:
        print(f"\n{'='*60}")
        print("✅ REGIÕES PARECEM OK!")
        print(f"{'='*60}")
        print(f"VIDA: {VIDA_REGION}")
        print(f"MANA: {MANA_REGION}")
        print(f"\nSalvar em saved_regions.json? (y/n)")
    else:
        print(f"\n{'='*60}")
        print("⚠️  REGIÕES PRECISAM AJUSTE!")
        print(f"{'='*60}")
        print(f"\n1. Veja as imagens salvas (vida_test_10x.png, mana_test_10x.png)")
        print(f"2. Edite os valores no script:")
        print(f"   VIDA_REGION = {VIDA_REGION}")
        print(f"   MANA_REGION = {MANA_REGION}")
        print(f"3. Execute novamente: python recalibrate_bars.py")
