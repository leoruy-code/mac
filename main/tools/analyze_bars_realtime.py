#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analisa barras de vida/mana em TEMPO REAL
Captura a imagem e mostra:
- Distribuição de cores RGB
- Gradiente da barra
- Sugestões de ranges RGB otimizados
"""

import numpy as np
from PIL import ImageGrab
import json
from pathlib import Path

# Regiões (sincronizadas com saved_regions.json)
VIDA_REGION = (1215, 282, 91, 7)
MANA_REGION = (1214, 294, 89, 10)

def analyze_bar(region, name, expected_pct):
    """Analisa barra e sugere ranges RGB"""
    print(f"\n{'='*60}")
    print(f"ANÁLISE: {name} (esperado: ~{expected_pct}%)")
    print(f"{'='*60}")
    
    left, top, width, height = region
    img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
    pixels = np.array(img)[:, :, :3]
    
    # Salva imagem
    img_path = Path(__file__).parent / f"{name.lower()}_captured.png"
    img.save(img_path)
    print(f"💾 Imagem salva: {img_path}")
    
    # Estatísticas RGB
    total_pixels = pixels.shape[0] * pixels.shape[1]
    print(f"\n📊 ESTATÍSTICAS RGB:")
    print(f"   Total de pixels: {total_pixels}")
    print(f"   Dimensões: {width}x{height}")
    
    # Analisa distribuição de cores
    r_vals = pixels[:, :, 0].flatten()
    g_vals = pixels[:, :, 1].flatten()
    b_vals = pixels[:, :, 2].flatten()
    
    print(f"\n🔴 Canal VERMELHO:")
    print(f"   Min: {r_vals.min()}, Max: {r_vals.max()}, Média: {r_vals.mean():.1f}")
    
    print(f"\n🟢 Canal VERDE:")
    print(f"   Min: {g_vals.min()}, Max: {g_vals.max()}, Média: {g_vals.mean():.1f}")
    
    print(f"\n🔵 Canal AZUL:")
    print(f"   Min: {b_vals.min()}, Max: {b_vals.max()}, Média: {b_vals.mean():.1f}")
    
    # Detecta pixels "cheios" vs "vazios" baseado na intensidade
    # Estratégia: Pixel brilhante (R>100 ou B>100) = cheio
    #             Pixel escuro (R<80 e G<80 e B<80) = vazio
    
    if name == "VIDA":
        # VIDA: Vermelho quando cheio
        mask_cheia = (pixels[:, :, 0] > 100)  # R > 100
        mask_vazia = (
            (pixels[:, :, 0] < 80) & 
            (pixels[:, :, 1] < 80) & 
            (pixels[:, :, 2] < 80)
        )
    else:
        # MANA: Azul quando cheio
        mask_cheia = (pixels[:, :, 2] > 100)  # B > 100
        mask_vazia = (
            (pixels[:, :, 0] < 80) & 
            (pixels[:, :, 1] < 80) & 
            (pixels[:, :, 2] < 80)
        )
    
    pixels_cheios = np.sum(mask_cheia)
    pixels_vazios = np.sum(mask_vazia)
    pixels_conhecidos = pixels_cheios + pixels_vazios
    
    if pixels_conhecidos > 0:
        pct_calculada = (pixels_cheios / pixels_conhecidos) * 100
    else:
        pct_calculada = 0
    
    print(f"\n📈 ANÁLISE DE PREENCHIMENTO:")
    print(f"   Pixels CHEIOS (brilhantes): {pixels_cheios} ({pixels_cheios/total_pixels*100:.1f}%)")
    print(f"   Pixels VAZIOS (escuros): {pixels_vazios} ({pixels_vazios/total_pixels*100:.1f}%)")
    print(f"   Pixels CONHECIDOS: {pixels_conhecidos} ({pixels_conhecidos/total_pixels*100:.1f}%)")
    print(f"   PORCENTAGEM CALCULADA: {pct_calculada:.1f}%")
    print(f"   ESPERADO: {expected_pct}%")
    print(f"   ERRO: {abs(pct_calculada - expected_pct):.1f}%")
    
    # Analisa pixels CHEIOS
    pixels_cheios_arr = pixels[mask_cheia]
    if len(pixels_cheios_arr) > 0:
        print(f"\n✅ PIXELS CHEIOS (amostra RGB):")
        print(f"   R: min={pixels_cheios_arr[:, 0].min()}, max={pixels_cheios_arr[:, 0].max()}, média={pixels_cheios_arr[:, 0].mean():.1f}")
        print(f"   G: min={pixels_cheios_arr[:, 1].min()}, max={pixels_cheios_arr[:, 1].max()}, média={pixels_cheios_arr[:, 1].mean():.1f}")
        print(f"   B: min={pixels_cheios_arr[:, 2].min()}, max={pixels_cheios_arr[:, 2].max()}, média={pixels_cheios_arr[:, 2].mean():.1f}")
        
        # Sugere range RGB para "cheia"
        r_min, r_max = pixels_cheios_arr[:, 0].min(), pixels_cheios_arr[:, 0].max()
        g_min, g_max = pixels_cheios_arr[:, 1].min(), pixels_cheios_arr[:, 1].max()
        b_min, b_max = pixels_cheios_arr[:, 2].min(), pixels_cheios_arr[:, 2].max()
        
        # Expande ranges em 10% para tolerância
        r_min = max(0, int(r_min * 0.9))
        r_max = min(255, int(r_max * 1.1))
        g_min = max(0, int(g_min * 0.9))
        g_max = min(255, int(g_max * 1.1))
        b_min = max(0, int(b_min * 0.9))
        b_max = min(255, int(b_max * 1.1))
        
        print(f"\n💡 RANGE SUGERIDO (CHEIA):")
        print(f"   'min': ({r_min}, {g_min}, {b_min}),")
        print(f"   'max': ({r_max}, {g_max}, {b_max})")
    
    # Analisa pixels VAZIOS
    pixels_vazios_arr = pixels[mask_vazia]
    if len(pixels_vazios_arr) > 0:
        print(f"\n❌ PIXELS VAZIOS (amostra RGB):")
        print(f"   R: min={pixels_vazios_arr[:, 0].min()}, max={pixels_vazios_arr[:, 0].max()}, média={pixels_vazios_arr[:, 0].mean():.1f}")
        print(f"   G: min={pixels_vazios_arr[:, 1].min()}, max={pixels_vazios_arr[:, 1].max()}, média={pixels_vazios_arr[:, 1].mean():.1f}")
        print(f"   B: min={pixels_vazios_arr[:, 2].min()}, max={pixels_vazios_arr[:, 2].max()}, média={pixels_vazios_arr[:, 2].mean():.1f}")
    
    # Mostra alguns pixels de exemplo (esquerda -> direita)
    print(f"\n🎨 GRADIENTE (esquerda → direita, linha do meio):")
    mid_y = height // 2
    for x in range(0, width, max(1, width // 10)):
        r, g, b = pixels[mid_y, x]
        print(f"   x={x:2d}: RGB({r:3d}, {g:3d}, {b:3d})")
    
    return pct_calculada

if __name__ == "__main__":
    print("🔍 ANÁLISE DE BARRAS EM TEMPO REAL")
    print("Analisando com valores ESPERADOS da imagem:")
    print("  - VIDA: ~60%")
    print("  - MANA: ~40%")
    
    import time
    print("\nCapturando em 3 segundos...")
    time.sleep(3)
    
    vida_pct = analyze_bar(VIDA_REGION, "VIDA", 60)
    mana_pct = analyze_bar(MANA_REGION, "MANA", 40)
    
    print(f"\n{'='*60}")
    print("RESUMO FINAL:")
    print(f"{'='*60}")
    print(f"VIDA: Calculado={vida_pct:.1f}% | Esperado=60% | Erro={abs(vida_pct-60):.1f}%")
    print(f"MANA: Calculado={mana_pct:.1f}% | Esperado=40% | Erro={abs(mana_pct-40):.1f}%")
    print(f"\n✅ Análise concluída! Verifique as imagens salvas em tools/")
