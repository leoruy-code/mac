#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                     TESTE DO SISTEMA DE HEALING                              ║
║                                                                              ║
║  Detecta HP/Mana usando OCR nos números totais                              ║
║  Envia teclas via Arduino quando atinge thresholds                           ║
║                                                                              ║
║  Thresholds:                                                                 ║
║    - Vida 90% → Tecla 3                                                     ║
║    - Vida 70% → Tecla 1                                                     ║
║    - Mana 90% → Tecla 3                                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import time
import json
from pathlib import Path
from PIL import ImageGrab
import easyocr
import numpy as np
from arduino_controller import ArduinoController

# ═══════════════════════════════════════════════════════════════════════════════
# CONFIGURAÇÕES
# ═══════════════════════════════════════════════════════════════════════════════

# Carrega regiões do arquivo
REGIONS_FILE = Path(__file__).parent / 'saved_regions.json'

# Thresholds de healing
VIDA_90_THRESHOLD = 90  # 90% → Tecla 3 (healing fraco)
VIDA_50_THRESHOLD = 50  # 50% → Tecla 1 (healing forte)
MANA_50_THRESHOLD = 50  # 50% → Tecla 3 (mana potion)

# Configuração Arduino
ARDUINO_PORT = 'COM16'
ARDUINO_BAUD = 115200

# Cooldowns (segundos)
COOLDOWN_TECLA_1 = 1.0  # Healing forte
COOLDOWN_TECLA_3 = 0.8  # Healing fraco/mana

# OCR Config
OCR_CONFIDENCE_MIN = 0.3  # Confiança mínima para aceitar OCR

# ═══════════════════════════════════════════════════════════════════════════════
# DETECTOR OCR DE HP/MANA
# ═══════════════════════════════════════════════════════════════════════════════

class HPManaDetector:
    """Detecta HP/Mana total usando OCR nos números"""
    
    def __init__(self):
        print("[OCR] 🔧 Inicializando EasyOCR...")
        self.reader = easyocr.Reader(['en'], gpu=False, verbose=False)
        print("[OCR] ✅ EasyOCR pronto!")
        
        # Carrega regiões
        self.regions = self._load_regions()
        
        # HP/Mana máximos (será detectado automaticamente)
        self.vida_max = None
        self.mana_max = None
        
    def _load_regions(self):
        """Carrega regiões do JSON"""
        try:
            with open(REGIONS_FILE, 'r') as f:
                regions = json.load(f)
            
            print(f"[OCR] ✅ Regiões carregadas de {REGIONS_FILE.name}")
            return regions
        except Exception as e:
            print(f"[OCR] ❌ Erro ao carregar regiões: {e}")
            return {}
    
    def _ler_numero(self, region_name: str, debug: bool = False) -> int:
        """
        Lê número de uma região usando OCR.
        
        Args:
            region_name: Nome da região ('vida_numero' ou 'mana_numero')
            debug: Se True, salva imagem para debug
        
        Returns:
            Número lido ou 0 se falha
        """
        if region_name not in self.regions:
            print(f"[OCR] ❌ Região '{region_name}' não encontrada!")
            return 0
        
        try:
            # Captura região
            left, top, width, height = self.regions[region_name]
            img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
            
            # Debug
            if debug:
                img.save(f'debug_{region_name}.png')
                print(f"[OCR] 📸 Imagem salva: debug_{region_name}.png")
            
            # Converte para numpy
            img_np = np.array(img)
            
            # OCR
            results = self.reader.readtext(img_np, detail=1)
            
            # Processa resultados
            for (bbox, text, confidence) in results:
                # Remove espaços e caracteres não-numéricos
                text_clean = ''.join(filter(str.isdigit, text))
                
                if text_clean and confidence >= OCR_CONFIDENCE_MIN:
                    numero = int(text_clean)
                    
                    if debug:
                        print(f"[OCR] 🔍 {region_name}: '{text}' → {numero} (conf: {confidence:.2f})")
                    
                    return numero
            
            if debug:
                print(f"[OCR] ⚠️  Nenhum número detectado em {region_name}")
            
            return 0
            
        except Exception as e:
            print(f"[OCR] ❌ Erro ao ler {region_name}: {e}")
            return 0
    
    def detectar_vida(self, debug: bool = False) -> dict:
        """
        Detecta vida atual e calcula porcentagem.
        
        Returns:
            {
                'atual': int,      # HP atual
                'max': int,        # HP máximo
                'porcentagem': float,  # 0-100
                'valido': bool     # Se detecção foi bem-sucedida
            }
        """
        vida_atual = self._ler_numero('vida_numero', debug=debug)
        
        # Atualiza vida máxima (assume que primeira leitura é máxima)
        if self.vida_max is None or vida_atual > self.vida_max:
            self.vida_max = vida_atual
            if debug:
                print(f"[VIDA] 📊 Vida máxima atualizada: {self.vida_max}")
        
        # Calcula porcentagem
        if self.vida_max and self.vida_max > 0:
            porcentagem = (vida_atual / self.vida_max) * 100
        else:
            porcentagem = 0
        
        return {
            'atual': vida_atual,
            'max': self.vida_max,
            'porcentagem': porcentagem,
            'valido': vida_atual > 0 and self.vida_max is not None
        }
    
    def detectar_mana(self, debug: bool = False) -> dict:
        """
        Detecta mana atual e calcula porcentagem.
        
        Returns:
            {
                'atual': int,      # Mana atual
                'max': int,        # Mana máximo
                'porcentagem': float,  # 0-100
                'valido': bool     # Se detecção foi bem-sucedida
            }
        """
        mana_atual = self._ler_numero('mana_numero', debug=debug)
        
        # Atualiza mana máxima
        if self.mana_max is None or mana_atual > self.mana_max:
            self.mana_max = mana_atual
            if debug:
                print(f"[MANA] 📊 Mana máxima atualizada: {self.mana_max}")
        
        # Calcula porcentagem
        if self.mana_max and self.mana_max > 0:
            porcentagem = (mana_atual / self.mana_max) * 100
        else:
            porcentagem = 0
        
        return {
            'atual': mana_atual,
            'max': self.mana_max,
            'porcentagem': porcentagem,
            'valido': mana_atual > 0 and self.mana_max is not None
        }


# ═══════════════════════════════════════════════════════════════════════════════
# SISTEMA DE HEALING
# ═══════════════════════════════════════════════════════════════════════════════

class HealingSystem:
    """Sistema de healing automático"""
    
    def __init__(self, arduino: ArduinoController, detector: HPManaDetector):
        self.arduino = arduino
        self.detector = detector
        
        # Controle de cooldowns
        self.last_tecla_1 = 0
        self.last_tecla_3_vida = 0
        self.last_tecla_3_mana = 0
    
    def _pode_usar_tecla(self, last_use: float, cooldown: float) -> bool:
        """Verifica se pode usar tecla (respeita cooldown)"""
        return (time.time() - last_use) >= cooldown
    
    def processar_vida(self, vida_info: dict, debug: bool = False) -> bool:
        """
        Processa vida e envia teclas se necessário.
        
        Returns:
            True se enviou alguma tecla
        """
        if not vida_info['valido']:
            return False
        
        pct = vida_info['porcentagem']
        atual = vida_info['atual']
        max_hp = vida_info['max']
        
        # Vida ≤ 50% → Tecla 1 (healing forte)
        if pct <= VIDA_50_THRESHOLD:
            if self._pode_usar_tecla(self.last_tecla_1, COOLDOWN_TECLA_1):
                print(f"[HEALING] 🔴 VIDA CRÍTICA! {atual}/{max_hp} ({pct:.1f}%) → Tecla 1 (healing forte)")
                self.arduino.press_key('1')
                self.last_tecla_1 = time.time()
                return True
            elif debug:
                print(f"[HEALING] ⏸️  Tecla 1 em cooldown...")
        
        # Vida ≤ 90% → Tecla 3 (healing fraco)
        elif pct <= VIDA_90_THRESHOLD:
            if self._pode_usar_tecla(self.last_tecla_3_vida, COOLDOWN_TECLA_3):
                print(f"[HEALING] 🟡 Vida baixa: {atual}/{max_hp} ({pct:.1f}%) → Tecla 3 (healing fraco)")
                self.arduino.press_key('3')
                self.last_tecla_3_vida = time.time()
                return True
            elif debug:
                print(f"[HEALING] ⏸️  Tecla 3 em cooldown...")
        
        elif debug:
            print(f"[VIDA] ✅ OK: {atual}/{max_hp} ({pct:.1f}%)")
        
        return False
    
    def processar_mana(self, mana_info: dict, debug: bool = False) -> bool:
        """
        Processa mana e envia teclas se necessário.
        
        Returns:
            True se enviou alguma tecla
        """
        if not mana_info['valido']:
            return False
        
        pct = mana_info['porcentagem']
        atual = mana_info['atual']
        max_mana = mana_info['max']
        
        # Mana ≤ 50% → Tecla 3
        if pct <= MANA_50_THRESHOLD:
            if self._pode_usar_tecla(self.last_tecla_3_mana, COOLDOWN_TECLA_3):
                print(f"[HEALING] 🔵 Mana baixa: {atual}/{max_mana} ({pct:.1f}%) → Tecla 3 (mana potion)")
                self.arduino.press_key('3')
                self.last_tecla_3_mana = time.time()
                return True
            elif debug:
                print(f"[HEALING] ⏸️  Tecla 3 (mana) em cooldown...")
        
        elif debug:
            print(f"[MANA] ✅ OK: {atual}/{max_mana} ({pct:.1f}%)")
        
        return False


# ═══════════════════════════════════════════════════════════════════════════════
# TESTE PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║         TESTE DO SISTEMA DE HEALING                     ║")
    print("╚══════════════════════════════════════════════════════════╝\n")
    
    print("📋 Configurações:")
    print(f"   • Vida ≤ 90% → Tecla 3 (healing fraco)")
    print(f"   • Vida ≤ 50% → Tecla 1 (healing forte)")
    print(f"   • Mana ≤ 50% → Tecla 3 (mana potion)")
    print(f"   • Cooldown Tecla 1: {COOLDOWN_TECLA_1}s")
    print(f"   • Cooldown Tecla 3: {COOLDOWN_TECLA_3}s\n")
    
    # Conecta Arduino
    print("─" * 60)
    print("🔌 CONECTANDO ARDUINO")
    print("─" * 60)
    arduino = ArduinoController(port=ARDUINO_PORT, baudrate=ARDUINO_BAUD)
    
    if not arduino.connect():
        print("\n❌ Falha ao conectar Arduino! Abortando...")
        return
    
    print()
    
    # Inicializa detector OCR
    print("─" * 60)
    print("🔧 INICIALIZANDO OCR")
    print("─" * 60)
    detector = HPManaDetector()
    print()
    
    # Cria sistema de healing
    healing = HealingSystem(arduino, detector)
    
    # Teste inicial (modo debug)
    print("─" * 60)
    print("🧪 TESTE INICIAL (3 segundos para posicionar tela)")
    print("─" * 60)
    time.sleep(3)
    
    print("\n📸 Capturando estado inicial...\n")
    
    vida_info = detector.detectar_vida(debug=True)
    print()
    mana_info = detector.detectar_mana(debug=True)
    print()
    
    if not vida_info['valido'] or not mana_info['valido']:
        print("❌ Falha na detecção inicial! Verifique:")
        print("   1. Tibia está aberto?")
        print("   2. Regiões estão calibradas corretamente?")
        print("   3. Números de HP/Mana estão visíveis?")
        arduino.disconnect()
        return
    
    print("✅ Detecção inicial bem-sucedida!\n")
    
    # Loop de monitoramento
    print("─" * 60)
    print("🔄 INICIANDO MONITORAMENTO (Ctrl+C para parar)")
    print("─" * 60)
    print()
    
    try:
        ciclo = 0
        while True:
            ciclo += 1
            
            # Detecta vida e mana
            vida = detector.detectar_vida(debug=False)
            mana = detector.detectar_mana(debug=False)
            
            # Processa healing
            enviou_vida = healing.processar_vida(vida, debug=True)
            enviou_mana = healing.processar_mana(mana, debug=True)
            
            # Status a cada 10 ciclos (se não enviou nada)
            if ciclo % 10 == 0 and not (enviou_vida or enviou_mana):
                print(f"[STATUS] Ciclo {ciclo} | Vida: {vida['porcentagem']:.1f}% | Mana: {mana['porcentagem']:.1f}%")
            
            # Aguarda próximo ciclo (200ms)
            time.sleep(0.2)
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrompido pelo usuário!")
    
    finally:
        print("\n" + "─" * 60)
        print("🔌 DESCONECTANDO")
        print("─" * 60)
        arduino.disconnect()
        print("\n✅ Teste finalizado!")


if __name__ == '__main__':
    main()
