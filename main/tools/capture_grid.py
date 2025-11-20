#!/usr/bin/env python3
"""
Captura área ampla ao redor das barras para análise manual
Salva imagem grande com grid de coordenadas
"""

from PIL import ImageGrab, ImageDraw, ImageFont
import time

print("Capturando área de status em 3 segundos...")
time.sleep(3)

# Área ampla (200x100 ao redor das barras estimadas)
x_start = 1200
y_start = 275
width = 120
height = 50

img = ImageGrab.grab(bbox=(x_start, y_start, x_start + width, y_start + height))

# Amplia 5x
large = img.resize((width * 5, height * 5), 0)  # NEAREST

# Desenha grid com coordenadas
draw = ImageDraw.Draw(large)

# Grid a cada 10 pixels (originais)
for x in range(0, width, 10):
    x_scaled = x * 5
    draw.line([(x_scaled, 0), (x_scaled, height * 5)], fill='yellow', width=1)
    # Coordenada real
    real_x = x_start + x
    draw.text((x_scaled + 2, 2), str(real_x), fill='yellow')

for y in range(0, height, 10):
    y_scaled = y * 5
    draw.line([(0, y_scaled), (width * 5, y_scaled)], fill='yellow', width=1)
    # Coordenada real
    real_y = y_start + y
    draw.text((2, y_scaled + 2), str(real_y), fill='yellow')

out_path = "barras_grid.png"
large.save(out_path)

print(f"✅ Salvo: {out_path}")
print(f"   Área capturada: ({x_start}, {y_start}) até ({x_start+width}, {y_start+height})")
print(f"   Tamanho: {width}x{height} (ampliado 5x = {width*5}x{height*5})")
print(f"\nVeja a imagem e identifique:")
print(f"  1. Onde começa a barra VERMELHA (vida)")
print(f"  2. Onde termina a barra VERMELHA")
print(f"  3. Onde começa a barra AZUL (mana)")
print(f"  4. Onde termina a barra AZUL")
