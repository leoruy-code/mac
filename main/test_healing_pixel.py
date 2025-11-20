#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              TESTE RÁPIDO D            if mana_pct <= MANA_50_THRESHOLD:
                if self._pode_usar(self.last_tecla_3_mana, COOLDOWN_TECLA_3):
                    if debug:
                        print(f"[HEALING] 🔵 Mana baixa: {mana_pct:.1f}% → Tecla 3 (mana potion)")
                    self.arduino.press_key('3')
                    self.last_tecla_3_mana = time.time()
                    acao = "TECLA_3_MANA"NG (PIXEL-BASED)                           ║
║                                                                              ║
║  Detecta HP/Mana usando análise de pixels coloridos nas barras              ║
║  MUITO MAIS RÁPIDO que OCR! (0.5ms vs 200ms)                                ║
║                                                                              ║
║  Thresholds:                                                                 ║
║    - Vida ≤ 90% → Tecla 3                                                   ║
║    - Vida ≤ 70% → Tecla 1                                                   ║
║    - Mana ≤ 90% → Tecla 3                                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import time
import json
from pathlib import Path
from PIL import ImageGrab
import numpy as np
from arduino_controller import ArduinoController

# ═══════════════════════════════════════════════════════════════════════════════
# CONFIGURAÇÕES
# ═══════════════════════════════════════════════════════════════════════════════

# Carrega regiões
REGIONS_FILE = Path(__file__).parent / 'saved_regions.json'

# Thresholds
VIDA_90_THRESHOLD = 90  # 90% → Tecla 3 (healing fraco)
VIDA_50_THRESHOLD = 50  # 50% → Tecla 1 (healing forte)
MANA_50_THRESHOLD = 50  # 50% → Tecla 3 (mana potion)

# Cooldowns (segundos)
COOLDOWN_TECLA_1 = 1.0
COOLDOWN_TECLA_3 = 0.8

# Cores RGB (baseado em detector_vida_mana.py)
VIDA_CHEIA_RGB = {'min': (60, 15, 15), 'max': (255, 100, 100)}
VIDA_VAZIA_RGB = {'min': (25, 25, 25), 'max': (55, 55, 55)}
MANA_CHEIA_RGB = {'min': (20, 20, 55), 'max': (120, 140, 255)}
MANA_VAZIA_RGB = {'min': (25, 25, 25), 'max': (55, 55, 55)}

# ═══════════════════════════════════════════════════════════════════════════════
# DETECTOR PIXEL
# ═══════════════════════════════════════════════════════════════════════════════

def rgb_in_range(pixel, color_range):
    """Verifica se pixel está no range RGB"""
    r, g, b = pixel
    min_r, min_g, min_b = color_range['min']
    max_r, max_g, max_b = color_range['max']
    return (min_r <= r <= max_r and min_g <= g <= max_g and min_b <= b <= max_b)


def detectar_porcentagem_pixel(region, cor_cheia, cor_vazia, debug=False):
    """
    Detecta porcentagem baseado em cores dos pixels.
    
    Returns:
        float: Porcentagem 0-100 ou None se erro
    """
    try:
        left, top, width, height = region
        img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
        pixels = np.array(img)
        
        pixels_cheios = 0
        pixels_vazios = 0
        
        for y in range(height):
            for x in range(width):
                pixel = tuple(pixels[y, x][:3])
                
                if rgb_in_range(pixel, cor_cheia):
                    pixels_cheios += 1
                elif rgb_in_range(pixel, cor_vazia):
                    pixels_vazios += 1
        
        pixels_conhecidos = pixels_cheios + pixels_vazios
        
        if pixels_conhecidos == 0:
            return None
        
        porcentagem = (pixels_cheios / pixels_conhecidos) * 100
        return porcentagem
        
    except Exception as e:
        if debug:
            print(f"❌ Erro na detecção: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# SISTEMA DE HEALING
# ═══════════════════════════════════════════════════════════════════════════════

class HealingSystemPixel:
    """Sistema de healing usando detecção por pixels"""
    
    def __init__(self, arduino, vida_region, mana_region):
        self.arduino = arduino
        self.vida_region = vida_region
        self.mana_region = mana_region
        
        # Cooldowns
        self.last_tecla_1 = 0
        self.last_tecla_3_vida = 0
        self.last_tecla_3_mana = 0
    
    def detectar_vida(self):
        """Detecta porcentagem de vida"""
        return detectar_porcentagem_pixel(
            self.vida_region, 
            VIDA_CHEIA_RGB, 
            VIDA_VAZIA_RGB
        )
    
    def detectar_mana(self):
        """Detecta porcentagem de mana"""
        return detectar_porcentagem_pixel(
            self.mana_region,
            MANA_CHEIA_RGB,
            MANA_VAZIA_RGB
        )
    
    def _pode_usar(self, last_use, cooldown):
        """Verifica cooldown"""
        return (time.time() - last_use) >= cooldown
    
    def processar_healing(self, debug=False):
        """
        Detecta vida/mana e envia teclas.
        
        Returns:
            dict: {'vida_pct': float, 'mana_pct': float, 'acao': str}
        """
        # Detecta
        vida_pct = self.detectar_vida()
        mana_pct = self.detectar_mana()
        
        acao = None
        
        # Verifica vida
        if vida_pct is not None:
            if vida_pct <= VIDA_50_THRESHOLD:
                if self._pode_usar(self.last_tecla_1, COOLDOWN_TECLA_1):
                    if debug:
                        print(f"[HEALING] 🔴 VIDA CRÍTICA! {vida_pct:.1f}% → Tecla 1 (healing forte)")
                    self.arduino.press_key('1')
                    self.last_tecla_1 = time.time()
                    acao = "TECLA_1_VIDA"
            
            elif vida_pct <= VIDA_90_THRESHOLD:
                if self._pode_usar(self.last_tecla_3_vida, COOLDOWN_TECLA_3):
                    if debug:
                        print(f"[HEALING] 🟡 Vida baixa: {vida_pct:.1f}% → Tecla 3 (healing fraco)")
                    self.arduino.press_key('3')
                    self.last_tecla_3_vida = time.time()
                    acao = "TECLA_3_VIDA"
        
        # Verifica mana
        if mana_pct is not None and acao is None:  # Só se não enviou vida
            if mana_pct <= MANA_50_THRESHOLD:
                if self._pode_usar(self.last_tecla_3_mana, COOLDOWN_TECLA_3):
                    if debug:
                        print(f"[HEALING] 🔵 Mana baixa: {mana_pct:.1f}% → Tecla 3")
                    self.arduino.press_key('3')
                    self.last_tecla_3_mana = time.time()
                    acao = "TECLA_3_MANA"
        
        return {
            'vida_pct': vida_pct,
            'mana_pct': mana_pct,
            'acao': acao
        }


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║      TESTE RÁPIDO DE HEALING (PIXEL-BASED)              ║")
    print("╚══════════════════════════════════════════════════════════╝\n")
    
    # Carrega regiões
    try:
        with open(REGIONS_FILE, 'r') as f:
            regions = json.load(f)
        
        vida_region = tuple(regions['vida'])
        mana_region = tuple(regions['mana'])
        
        print(f"✅ Regiões carregadas:")
        print(f"   Vida: {vida_region}")
        print(f"   Mana: {mana_region}\n")
    except Exception as e:
        print(f"❌ Erro ao carregar regiões: {e}")
        return
    
    # Conecta Arduino
    print("─" * 60)
    print("🔌 CONECTANDO ARDUINO")
    print("─" * 60)
    arduino = ArduinoController(port='COM16', baudrate=115200)
    
    if not arduino.connect():
        print("\n❌ Falha ao conectar! Abortando...")
        return
    
    print()
    
    # Cria sistema
    healing = HealingSystemPixel(arduino, vida_region, mana_region)
    
    # Teste inicial
    print("─" * 60)
    print("🧪 TESTE INICIAL (3 segundos)")
    print("─" * 60)
    time.sleep(3)
    
    vida = healing.detectar_vida()
    mana = healing.detectar_mana()
    
    print(f"\n📊 Estado inicial:")
    print(f"   Vida: {vida:.1f}%" if vida else "   Vida: ❌ Erro")
    print(f"   Mana: {mana:.1f}%" if mana else "   Mana: ❌ Erro")
    print()
    
    if vida is None or mana is None:
        print("❌ Falha na detecção! Verifique calibração.")
        arduino.disconnect()
        return
    
    # Loop
    print("─" * 60)
    print("🔄 MONITORAMENTO ATIVO (Ctrl+C para parar)")
    print("─" * 60)
    print()
    
    try:
        ciclo = 0
        while True:
            ciclo += 1
            
            # Processa
            resultado = healing.processar_healing(debug=True)
            
            # Status periódico
            if ciclo % 20 == 0:
                v = resultado['vida_pct']
                m = resultado['mana_pct']
                print(f"[STATUS] Ciclo {ciclo} | Vida: {v:.1f}% | Mana: {m:.1f}%")
            
            time.sleep(0.2)  # 200ms = 5 checks/segundo
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrompido!")
    
    finally:
        print("\n" + "─" * 60)
        arduino.disconnect()
        print("✅ Finalizado!\n")


if __name__ == '__main__':
    main()
