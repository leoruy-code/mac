#!/usr/bin/env python3
"""
Mostra coordenadas do mouse em TEMPO REAL
Pressione ESC para sair
"""

import pyautogui
import time
from pynput import keyboard

running = True

def on_press(key):
    global running
    if key == keyboard.Key.esc:
        running = False
        return False

print("="*60)
print("RASTREADOR DE COORDENADAS DO MOUSE")
print("="*60)
print("Mova o mouse sobre as barras e anote as coordenadas!")
print("Pressione ESC para sair\n")

listener = keyboard.Listener(on_press=on_press)
listener.start()

try:
    while running:
        x, y = pyautogui.position()
        pixel = pyautogui.pixel(x, y)
        
        # Identifica cor
        r, g, b = pixel
        cor_nome = ""
        if r > 150 and g < 100 and b < 100:
            cor_nome = "VERMELHO (VIDA!)"
        elif b > 150 and r < 100:
            cor_nome = "AZUL (MANA!)"
        elif r > 200 and g > 200 and b > 200:
            cor_nome = "BRANCO (moldura)"
        elif r < 80 and g < 80 and b < 80:
            cor_nome = "PRETO (vazio)"
        else:
            cor_nome = "Outro"
        
        # Limpa linha e mostra info
        print(f"\r Mouse: ({x:4d}, {y:4d}) | RGB({r:3d},{g:3d},{b:3d}) | {cor_nome}          ", end="", flush=True)
        time.sleep(0.1)

except KeyboardInterrupt:
    pass

print("\n\nEncerrado!")
