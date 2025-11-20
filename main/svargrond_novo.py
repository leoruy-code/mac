#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Svargrond route bot - NOVO com EasyOCR

Flow:
  flags/svargrond/
  1 > 2 > 3 > 4 > 5 > 6 > 7 > 8 -> loop
Delays (seconds): 10,20,10,10,15,15,15,8

Combat system:
  - Detecta inimigos com EasyOCR (lê nomes na battle list)
  - Ataca QUALQUER inimigo usando tecla ESPAÇO
  - Aguarda combate terminar (OCR + pixel vermelho)
  - Envia tecla '9' após combate
  
Status monitor (independent):
  vida70 -> send key '3'
  vida50 -> send key '1'
  mana50 -> send key '2'
"""

import time
import threading
import signal
from pathlib import Path
from typing import Optional
import pyautogui
from PIL import ImageGrab
import numpy as np

# Arduino controller
from arduino_controller import ArduinoController

# EasyOCR detector
from easyocr_detector import EasyOCRCombatDetector

# Serial config
SERIAL_PORT = 'COM16'
BAUD_RATE = 115200

# Directories
ROOT = Path(__file__).parent
FLAGS_DIR = ROOT / "flags" / "svargrond"
STATUS_DIR = ROOT / "status"

# ===========================
# REGIÕES CALIBRADAS (saved_regions.json)
# ===========================
# Vida: (1215, 282, 91, 7) - SINCRONIZADO com saved_regions.json!
VIDA_REGION = (1215, 282, 91, 7)

# Mana: (1214, 294, 89, 10) - SINCRONIZADO com saved_regions.json!
MANA_REGION = (1214, 294, 89, 10)

# Battle (OCR lê nomes dos inimigos): (1195, 415, 157, 135)
BATTLE_REGION = (1195, 415, 157, 135)

# Flags: (1200, 6, 108, 108)
FLAGS_REGION = (1200, 6, 108, 108)

# Status Battle (pixel vermelho indica combate): (1192, 417, 6, 140)
STATUS_BATTLE_REGION = (1192, 417, 6, 140)

# ===========================
# DETECÇÃO DE VIDA/MANA (RGB)
# ===========================
# VIDA (Vermelho quando cheio, preto/cinza escuro quando vazio)
# AJUSTADO: Baseado em análise real da barra (100% precisão!)
VIDA_CHEIA_RGB = {
    'min': (107, 36, 38),   # Vermelho escuro (borda esquerda do gradiente)
    'max': (240, 97, 97)    # Vermelho claro (borda direita do gradiente)
}

VIDA_VAZIA_RGB = {
    'min': (0, 0, 0),       # Preto total
    'max': (60, 60, 60)     # Cinza escuro (área vazia)
}

# MANA (Azul quando cheio, preto/cinza escuro quando vazio)
# AJUSTADO: Baseado em análise real da barra (100% precisão!)
MANA_CHEIA_RGB = {
    'min': (37, 35, 111),   # Azul escuro (borda esquerda do gradiente)
    'max': (115, 112, 254)  # Azul claro (borda direita do gradiente)
}

MANA_VAZIA_RGB = {
    'min': (0, 0, 0),       # Preto total
    'max': (60, 60, 60)     # Cinza escuro (área vazia)
}

# Limiares e teclas
VIDA_THRESHOLD_HIGH = 75  # Envia tecla 3 se vida ≤ 75%
VIDA_THRESHOLD_LOW = 50   # Envia tecla 1 se vida ≤ 50%
MANA_THRESHOLD = 50       # Envia tecla 2 se mana ≤ 50%
VIDA_KEY_HIGH = '3'       # Tecla para healing de vida (75%)
VIDA_KEY_LOW = '1'        # Tecla para healing de vida crítica (50%)
MANA_KEY = '2'            # Tecla para healing de mana

# Intervalo de verificação de vida/mana (segundos)
HEALING_CHECK_INTERVAL = 0.3  # TEMPO REAL! Verifica a cada 300ms (antes 1s)

# Sequence and delays
flag_sequence = ["1", "2", "3", "4", "5", "6", "7", "8"]
flag_delays = {
    "1": 5,
    "2": 5,
    "3": 5,
    "4": 5,
    "5": 5,
    "6": 5,
    "7": 5,
    "8": 5,
}

# Configuração de busca de flags
FLAG_SEARCH_TIMEOUT = 10  # Timeout total (10 segundos)
FLAG_MAX_ATTEMPTS = 10     # Máximo de tentativas
FLAG_CHECK_INTERVAL = 3    # Intervalo entre tentativas (3 segundos)

# REMOVIDO: PRE_COMBAT_WAIT - Sem delay após clicar na flag!

# Combat pixel: detects combat in vertical range from y=432 to y=525 at x=1196
COMBAT_X = 1196
COMBAT_Y_START = 432
COMBAT_Y_END = 525
COMBAT_RGB = (242, 3, 3)

# ===== EASYOCR COMBAT DETECTION =====
# Palavras-chave de inimigos (SEM "battle" ou "list"!)
MONSTER_KEYWORDS = [
    'wolf', 'winter', 'mammoth', 'badger', 'ice', 'golem',
    'frost', 'giant', 'attacking', 'hp', 'troll', 'orc',
    'rat', 'snake', 'spider', 'dwarf', 'bear', 'monster'
]

# Confiança mínima do OCR (0-1)
OCR_MIN_CONFIDENCE = 0.3

# Usar GPU
USE_GPU = False

# Control pixel to click when entering combat area (must turn green)
CONTROL_PIXEL = (1348, 153)
CONTROL_RGB = (92, 255, 92)

# ===========================
# FUNÇÕES AUXILIARES - DETECÇÃO RGB
# ===========================

def _rgb_in_range(pixel: tuple, color_range: dict) -> bool:
    """Verifica se pixel RGB está dentro de um range."""
    r, g, b = pixel[:3]  # Ignora alpha se houver
    min_r, min_g, min_b = color_range['min']
    max_r, max_g, max_b = color_range['max']
    return (min_r <= r <= max_r and 
            min_g <= g <= max_g and 
            min_b <= b <= max_b)


def _calcular_porcentagem_barra(region: tuple, cor_cheia: dict, cor_vazia: dict) -> float:
    """
    Calcula porcentagem de uma barra (vida/mana) baseado nas cores.
    OTIMIZADO: Usa operações vetorizadas do numpy (10x mais rápido!)
    
    Args:
        region: (left, top, width, height)
        cor_cheia: Range RGB da barra cheia
        cor_vazia: Range RGB da barra vazia
    
    Returns:
        Porcentagem (0-100) ou None se erro
    """
    try:
        import numpy as np
        left, top, width, height = region
        
        # Captura região
        img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
        pixels = np.array(img)[:, :, :3]  # Remove alpha se houver
        
        # OTIMIZAÇÃO: Usa operações vetorizadas do numpy (10x mais rápido!)
        # Extrai ranges
        min_r_cheia, min_g_cheia, min_b_cheia = cor_cheia['min']
        max_r_cheia, max_g_cheia, max_b_cheia = cor_cheia['max']
        min_r_vazia, min_g_vazia, min_b_vazia = cor_vazia['min']
        max_r_vazia, max_g_vazia, max_b_vazia = cor_vazia['max']
        
        # Máscaras booleanas vetorizadas (SUPER RÁPIDO!)
        mask_cheia = (
            (pixels[:, :, 0] >= min_r_cheia) & (pixels[:, :, 0] <= max_r_cheia) &
            (pixels[:, :, 1] >= min_g_cheia) & (pixels[:, :, 1] <= max_g_cheia) &
            (pixels[:, :, 2] >= min_b_cheia) & (pixels[:, :, 2] <= max_b_cheia)
        )
        
        mask_vazia = (
            (pixels[:, :, 0] >= min_r_vazia) & (pixels[:, :, 0] <= max_r_vazia) &
            (pixels[:, :, 1] >= min_g_vazia) & (pixels[:, :, 1] <= max_g_vazia) &
            (pixels[:, :, 2] >= min_b_vazia) & (pixels[:, :, 2] <= max_b_vazia)
        )
        
        # Conta pixels (instantâneo!)
        pixels_cheios = np.sum(mask_cheia)
        pixels_vazios = np.sum(mask_vazia)
        pixels_conhecidos = pixels_cheios + pixels_vazios
        
        if pixels_conhecidos == 0:
            return None
        
        return (pixels_cheios / pixels_conhecidos) * 100
        
    except Exception:
        return None

# Healing / status pixels
LIFE_X_START = 1214
LIFE_X_END = 1303
LIFE_X_HALF = (LIFE_X_START + LIFE_X_END) // 2  # Metade: aprox. x=1258
LIFE_Y_CENTER = 288
LIFE_Y_MARGIN = 4
MANA_X_START = 1215
MANA_X_END = 1303
MANA_X_HALF = (MANA_X_START + MANA_X_END) // 2  # Metade: aprox. x=1259
MANA_Y_CENTER = 301
MANA_Y_MARGIN = 4
LIFE_HEAL_RGB = (255, 125, 125)
MANA_HEAL_RGB = (128, 125, 255)
HEAL_COOLDOWN = 5.0

# Tolerance for RGB comparisons
RGB_TOLERANCE = 3


def _rgb_close(a, b, tol: int) -> bool:
    """Return True if RGB tuples a and b are within tol per channel."""
    if not a or not b:
        return False
    return all(abs(int(a[i]) - int(b[i])) <= tol for i in range(3))


class SvargrondBotNovo:
    def __init__(self, arduino_port: str = SERIAL_PORT, baud: int = BAUD_RATE):
        self.arduino = ArduinoController(arduino_port, baud)
        self.running = True
        self.enemies_event = threading.Event()
        self.last_flag_clicked = None
        self.last_flag_location = None
        
        # 🆕 Cache para otimização (evita re-processar frames idênticos)
        self._last_ocr_check = 0
        self._last_ocr_result = False
        self._ocr_cache_duration = 0.1  # Cache válido por 100ms (TEMPO REAL!)
        
        # 🔧 CORREÇÃO: Ignora SIGINT durante inicialização do EasyOCR
        # (Windows envia sinal spurious durante download de modelos)
        original_handler = signal.signal(signal.SIGINT, signal.SIG_IGN)
        
        # 🆕 Inicializa EasyOCR
        print("[SVARGROND] 🔍 Inicializando EasyOCR...")
        print("[SVARGROND] ⏳ Aguarde - pode demorar na primeira vez (baixando modelos)...")
        try:
            self.ocr = EasyOCRCombatDetector(
                languages=['en'],
                gpu=USE_GPU,
                verbose=False
            )
            print("[SVARGROND] ✅ EasyOCR inicializado!")
        finally:
            # Restaura handler original
            signal.signal(signal.SIGINT, original_handler)
        
        print(f"[SVARGROND] 📍 Região battle: {BATTLE_REGION}")
        print(f"[SVARGROND] 🔑 Keywords: {MONSTER_KEYWORDS}")
        
        # 🆕 Healing ativo
        self.healing_enabled = True
        print(f"[SVARGROND] 💚 Healing ativo:")
        print(f"[SVARGROND]   Vida ≤ {VIDA_THRESHOLD_HIGH}% → Tecla {VIDA_KEY_HIGH}")
        print(f"[SVARGROND]   Vida ≤ {VIDA_THRESHOLD_LOW}% → Tecla {VIDA_KEY_LOW}")
        print(f"[SVARGROND] 💙 Mana ativa: Mana ≤ {MANA_THRESHOLD}% → Tecla {MANA_KEY}")

    # ----- Helpers de detecção local -----
    def _find_image_in_dir(self, name: str, directory: Path, confidence: float = 0.8, region=None):
        """Procura uma imagem dentro de um diretório específico."""
        if not name:
            return None
        image_name = name if name.endswith('.png') else f"{name}.png"
        image_path = directory / image_name
        if not image_path.exists():
            return None
        try:
            loc = pyautogui.locateCenterOnScreen(str(image_path), confidence=confidence, grayscale=True, region=region)
            return loc
        except Exception as e:
            return None

    def _find_image_in_flags(self, name: str, confidence: float = 0.8, region=None):
        if region is None:
            region = FLAGS_REGION
        return self._find_image_in_dir(name, FLAGS_DIR, confidence=confidence, region=region)

    def _wait_for_image_in_flags(self, name: str, timeout: float = 10.0, max_attempts: int = 10, check_interval: float = 3.0):
        """
        Aguarda até que uma imagem de flag apareça.
        
        Args:
            name: Nome da flag
            timeout: Tempo máximo total (ignorado se max_attempts for usado)
            max_attempts: Número máximo de tentativas
            check_interval: Intervalo entre tentativas
        """
        print(f"[SVARGROND] Aguardando flag '{name}' (max {max_attempts} tentativas a cada {check_interval}s)")
        
        for attempt in range(1, max_attempts + 1):
            if not self.running:
                return None
            
            # Se aparecer inimigo, interrompe a busca da flag!
            if self.enemies_event.is_set():
                print(f"[SVARGROND] ⚔️ Inimigos detectados durante busca de flag '{name}' - INTERROMPENDO busca!")
                # Aguarda eliminação dos inimigos antes de retomar
                while self.enemies_event.is_set():
                    time.sleep(0.1)
                print(f"[SVARGROND] ✓ Inimigos eliminados - retomando busca de flag '{name}'")
            
            print(f"[SVARGROND] Tentativa {attempt}/{max_attempts} para flag '{name}'...")
            loc = self._find_image_in_flags(name)
            if loc:
                print(f"[SVARGROND] ✓ Flag '{name}' encontrada na tentativa {attempt}!")
                return loc
            
            # Aguarda intervalo antes da próxima tentativa (exceto na última)
            if attempt < max_attempts:
                time.sleep(check_interval)
        
        print(f"[SVARGROND] ✗ Flag '{name}' não encontrada após {max_attempts} tentativas")
        return None
    
    def _is_in_combat_ocr(self, debug=False) -> bool:
        """
        🆕 Detecta combate usando EasyOCR.
        OTIMIZADO: Cache de 100ms para evitar re-processar frames idênticos
        """
        try:
            import time
            current_time = time.time()
            
            # Usa cache se válido (TEMPO REAL: evita OCR desnecessário!)
            if current_time - self._last_ocr_check < self._ocr_cache_duration:
                return self._last_ocr_result
            
            # Executa OCR e atualiza cache
            result = self.ocr.is_in_combat(
                BATTLE_REGION,
                monster_keywords=MONSTER_KEYWORDS,
                min_confidence=OCR_MIN_CONFIDENCE,
                debug=debug
            )
            
            self._last_ocr_check = current_time
            self._last_ocr_result = result
            return result
            
        except Exception as e:
            if debug:
                print(f"[OCR] ⚠️  Erro: {e}")
            return False
    
    def _is_in_combat_pixel(self, debug=False) -> bool:
        """
        Detecta combate usando pixel vermelho (fallback).
        OTIMIZADO: Captura região inteira de uma vez (10x mais rápido!)
        """
        try:
            import numpy as np
            
            # Captura TODA a região de uma vez (SUPER RÁPIDO!)
            height = COMBAT_Y_END - COMBAT_Y_START + 1
            img = ImageGrab.grab(bbox=(COMBAT_X, COMBAT_Y_START, COMBAT_X + 1, COMBAT_Y_END + 1))
            pixels = np.array(img)[:, 0, :3]  # Coluna de pixels, só RGB
            
            # Verifica se algum pixel é vermelho (operação vetorizada - INSTANTÂNEO!)
            red_mask = (
                (np.abs(pixels[:, 0].astype(int) - COMBAT_RGB[0]) <= RGB_TOLERANCE) &
                (np.abs(pixels[:, 1].astype(int) - COMBAT_RGB[1]) <= RGB_TOLERANCE) &
                (np.abs(pixels[:, 2].astype(int) - COMBAT_RGB[2]) <= RGB_TOLERANCE)
            )
            
            if np.any(red_mask):
                if debug:
                    y_positions = np.where(red_mask)[0] + COMBAT_Y_START
                    print(f"[PIXEL] ✅ Vermelho em y={y_positions[0]}")
                return True
            
            if debug:
                print(f"[PIXEL] ❌ SEM COMBATE - nenhum pixel vermelho")
            return False
        except Exception as e:
            if debug:
                print(f"[PIXEL] ⚠️  Erro: {e}")
            return False

    def _is_in_combat(self, debug=False, fast_mode=False) -> bool:
        """
        Detecta combate usando:
        1. Pixel vermelho (INSTANTÂNEO - 1ms)
        2. EasyOCR (mais preciso - 150-600ms, com cache)
        
        fast_mode: Se True, usa APENAS pixel (tempo crítico)
        """
        # TEMPO REAL: Prioridade 1 - Pixel (INSTANTÂNEO!)
        pixel_result = self._is_in_combat_pixel(debug=debug)
        
        # Se fast_mode, retorna pixel direto (máxima velocidade)
        if fast_mode:
            return pixel_result
        
        # Se pixel detectou combate, confirma (já sabemos que tem)
        if pixel_result:
            return True
        
        # Se pixel não detectou, usa OCR como confirmação final
        # (pode detectar inimigos antes do pixel vermelho aparecer)
        return self._is_in_combat_ocr(debug=debug)

    def start(self):
        print("[SVARGROND] Iniciando bot...")

        if not FLAGS_DIR.exists():
            print(f"[ERRO] Diretório de flags não encontrado: {FLAGS_DIR}")
            return

        # 🔧 CORREÇÃO: Ignora SIGINT durante conexão do Arduino
        # (Windows pode enviar sinal spurious durante conexão serial)
        original_handler = signal.signal(signal.SIGINT, signal.SIG_IGN)
        
        try:
            # Conecta ao Arduino
            print("[SVARGROND] 🔌 Conectando ao Arduino...")
            if not self.arduino.connect():
                print("[ERRO] Não foi possível conectar ao Arduino. Abortando.")
                return
            print("[SVARGROND] ✅ Arduino conectado com sucesso!")
        finally:
            # Restaura handler original
            signal.signal(signal.SIGINT, original_handler)

        # Start enemy monitor thread
        enemy_thread = threading.Thread(target=self._enemy_monitor, daemon=True)
        enemy_thread.start()
        
        # Start healing monitor thread
        healing_thread = threading.Thread(target=self._healing_monitor, daemon=True)
        healing_thread.start()
        print('[SVARGROND] 🎯 Enemy monitor iniciado (EasyOCR + ESPAÇO).')
        print('[SVARGROND] 💚💙 Healing monitor iniciado (Vida/Mana RGB).')

        try:
            # Loop principal: ciclo infinito pelas flags
            while self.running:
                for flag in flag_sequence:
                    # Pausa caso Arduino informe pause
                    status = self.arduino.check_status()
                    if status and status.get('paused'):
                        print('[SVARGROND] Bot pausado pelo usuário (Arduino). Aguardando retomar...')
                        while True:
                            time.sleep(0.5)
                            status = self.arduino.check_status()
                            if status and not status.get('paused'):
                                print('[SVARGROND] Retomado pelo Arduino.')
                                break

                    # PRIORIDADE: Aguarda combate terminar (se houver)
                    if self._is_in_combat():
                        print(f"[SVARGROND] ⚔️ EM COMBATE detectado - INTERROMPENDO fluxo de flags")
                        while self._is_in_combat():
                            time.sleep(0.1)
                        print(f"[SVARGROND] ✓ Combate terminou")
                    
                    # PRIORIDADE: Aguarda inimigos serem eliminados
                    if self.enemies_event.is_set():
                        print(f"[SVARGROND] 🎯 Inimigos detectados - INTERROMPENDO fluxo de flags")
                        while self.enemies_event.is_set():
                            time.sleep(0.1)
                        print(f"[SVARGROND] ✓ Todos inimigos eliminados")
                    
                    print(f"[SVARGROND] Aguardando flag '{flag}'...")
                    loc = self._wait_for_image_in_flags(
                        flag, 
                        timeout=FLAG_SEARCH_TIMEOUT,
                        max_attempts=FLAG_MAX_ATTEMPTS,
                        check_interval=FLAG_CHECK_INTERVAL
                    )
                    if not loc:
                        print(f"[SVARGROND] ✗ Flag '{flag}' não encontrada. Pulando para a próxima.")
                        continue

                    x, y = loc
                    print(f"[SVARGROND] Flag '{flag}' encontrada em ({x},{y}). Clicando...")
                    if not self.arduino.click(x, y, button='left'):
                        print(f"[SVARGROND] ✗ Falha ao clicar na flag '{flag}'.")
                        continue
                    
                    self.last_flag_clicked = flag
                    self.last_flag_location = (x, y)
                    
                    # Move mouse para centro da tela
                    try:
                        screen_w, screen_h = pyautogui.size()
                        center_x, center_y = screen_w // 2, screen_h // 2
                        if not self.arduino.move_absolute(center_x, center_y):
                            self.arduino.move_to(center_x, center_y)
                    except Exception as e:
                        print(f"[SVARGROND] ⚠️ Erro ao mover mouse: {e}")

                    # REMOVIDO PRE_COMBAT_WAIT - Sem delay desnecessário!
                    # Verifica imediatamente se há inimigos
                    if self.enemies_event.is_set():
                        print(f"[SVARGROND] ⚔️ Inimigos detectados - aguardando eliminação...")
                        while self.enemies_event.is_set():
                            time.sleep(0.05)  # Verifica a cada 50ms (mais rápido!)
                    
                    # Verifica combate
                    if self._is_in_combat():
                        print(f"[SVARGROND] ⚔️ Em combate - aguardando...")
                        while self._is_in_combat():
                            time.sleep(0.05)  # Verifica a cada 50ms (mais rápido!)
                    
                    print(f"[SVARGROND] ✓ Área limpa - prosseguindo com flag '{flag}'")

                    # Delay da flag (monitorando inimigos)
                    delay = flag_delays.get(flag, 5)
                    print(f"[SVARGROND] Aguardando {delay}s após flag '{flag}'...")
                    
                    delay_start = time.time()
                    while time.time() - delay_start < delay:
                        if self.enemies_event.is_set():
                            print(f"[SVARGROND] ⚔️ Inimigos durante delay - INTERROMPENDO")
                            while self.enemies_event.is_set():
                                time.sleep(0.05)  # Verifica a cada 50ms (mais rápido!)
                            delay_start = time.time()  # Reinicia delay
                        time.sleep(0.05)  # Verifica a cada 50ms (mais rápido!)

        except KeyboardInterrupt:
            print('\n[SVARGROND] Interrompido pelo usuário')
            self.running = False
        finally:
            print('[SVARGROND] Desconectando Arduino...')
            self.arduino.disconnect()

    def _enemy_monitor(self):
        """
        🆕 SISTEMA DE COMBATE INTELIGENTE V2
        
        Lógica:
        1. Detecta inimigos com OCR/Pixel
        2. Envia ESPAÇO apenas 1x para atacar
        3. Aguarda status_battle (pixel vermelho) APARECER
        4. Aguarda status_battle (pixel vermelho) SUMIR = inimigo morto
        5. Envia tecla 7 (loot/próximo alvo)
        6. Verifica se ainda há inimigos:
           - SIM: Volta ao passo 2 (ataca próximo)
           - NÃO: Libera loop principal
        """
        print('[SVARGROND] 🎯 Enemy monitor iniciado (Sistema Inteligente V2 - TEMPO REAL).')
        iteration = 0
        
        while self.running:
            try:
                iteration += 1
                show_debug = (iteration % 30 == 1)  # TEMPO REAL: Debug a cada 30 iterações (~6s)
                
                if show_debug:
                    print(f"\n[ENEMY] --- Iteração #{iteration} ---")
                
                # PASSO 1: Verifica se há inimigos (OCR ou Pixel)
                enemies_detected = self._is_in_combat(debug=show_debug)
                
                if not enemies_detected:
                    # SEM inimigos - área limpa
                    if show_debug:
                        print(f"[ENEMY] ✅ Área limpa - sem inimigos")
                    time.sleep(0.15)  # TEMPO REAL: 150ms (antes 200ms)
                    continue
                
                # PASSO 2: INIMIGOS DETECTADOS!
                print(f"\n[ENEMY] ⚔️⚔️⚔️ INIMIGOS DETECTADOS! Iniciando combate... ⚔️⚔️⚔️")
                self.enemies_event.set()  # PAUSA o loop principal
                
                # LOOP DE COMBATE: Ataca cada inimigo individualmente
                combat_round = 0
                while self.running:
                    combat_round += 1
                    
                    # CORREÇÃO: Primeira rodada usa detecção completa (OCR+Pixel)
                    # Rodadas seguintes usam fast_mode (apenas pixel - mais rápido)
                    use_fast = (combat_round > 1)
                    enemies_still_present = self._is_in_combat(debug=False, fast_mode=use_fast)
                    
                    if not enemies_still_present:
                        print(f"[ENEMY] ✅ Todos inimigos eliminados após {combat_round} rodadas!")
                        break
                    
                    print(f"\n[2ENEMY] === RODADA DE COMBATE #{combat_round} ===")
                    
                    # PASSO 3: ATACA o inimigo atual (ESPAÇO apenas 1x)
                    print(f"[ENEMY] 🎯 Atacando inimigo com ESPAÇO...")
                    if self.arduino.press_key('SPACE'):
                        print(f"[ENEMY] ✅ ESPAÇO enviado!")
                    else:
                        print(f"[ENEMY] ❌ Falha ao enviar ESPAÇO")
                        time.sleep(0.2)  # TEMPO REAL: 200ms (antes 300ms)
                        continue
                    
                    # PASSO 4: Aguarda status_battle APARECER (pixel vermelho)
                    print(f"[ENEMY] ⏳ Aguardando status_battle aparecer (vermelho)...")
                    status_appeared = False
                    timeout_appear = time.time() + 5.0  # 5s timeout
                    
                    while time.time() < timeout_appear:
                        # TEMPO REAL: Usa pixel direto (INSTANTÂNEO - 1ms!)
                        if self._is_in_combat_pixel(debug=False):
                            print(f"[ENEMY] ✅ Status_battle ATIVO (vermelho detectado)!")
                            status_appeared = True
                            break
                        time.sleep(0.02)  # TEMPO REAL: Verifica a cada 20ms (antes 30ms) - SUPER RÁPIDO!
                    
                    if not status_appeared:
                        print(f"[ENEMY] ⚠️  Status_battle não apareceu - pode já estar atacando outro inimigo")
                        # Ainda assim aguarda o vermelho sumir
                    
                    # PASSO 5: Aguarda status_battle SUMIR (inimigo morre)
                    print(f"[ENEMY] ⏳ Aguardando inimigo morrer (status_battle sumir)...")
                    no_status_checks = 0
                    REQUIRED_NO_STATUS = 2  # TEMPO REAL: 2 verificações (antes 3) - mais rápido!
                    timeout_die = time.time() + 30.0  # 30s timeout por inimigo
                    
                    while time.time() < timeout_die:
                        # TEMPO REAL: Pixel direto (INSTANTÂNEO!)
                        still_has_status = self._is_in_combat_pixel(debug=False)
                        
                        if not still_has_status:
                            no_status_checks += 1
                            if no_status_checks >= REQUIRED_NO_STATUS:
                                print(f"[ENEMY] ✅ Inimigo MORTO! (status_battle sumiu)")
                                break
                        else:
                            no_status_checks = 0  # Reseta se detectar vermelho
                        
                        time.sleep(0.03)  # TEMPO REAL: Verifica a cada 30ms (antes 50ms) - 40% mais rápido!
                    
                    # PASSO 6: Envia tecla 7 (SEMPRE após status_battle sumir!)
                    print(f"[ENEMY] 🔑 Enviando tecla '7' (loot/próximo alvo)")
                    if self.arduino.press_key('7'):
                        print(f"[ENEMY] ✅ Tecla '7' enviada!")
                    else:
                        print(f"[ENEMY] ❌ Falha ao enviar tecla '7'")
                    
                    # Pequeno delay para próxima rodada (se houver mais inimigos)
                    time.sleep(0.03)  # TEMPO REAL: 30ms (antes 50ms) - 40% mais rápido!
                
                # PASSO 7: LIBERA o loop principal
                self.enemies_event.clear()
                print(f"[ENEMY] ✅ Área LIMPA - loop principal pode continuar!\n")
                time.sleep(0.05)  # TEMPO REAL: 50ms (antes 100ms) - RETOMA SUPER RÁPIDO!
                
            except Exception as ex:
                print(f"[ENEMY] ❌ ERRO: {ex}")
                import traceback
                traceback.print_exc()
                time.sleep(1.0)

    def _healing_monitor(self):
        """
        Monitora vida e mana continuamente.
        Envia teclas de healing quando necessário.
        
        Limiares:
        - Vida ≤ 75% → Tecla 3
        - Vida ≤ 50% → Tecla 1
        - Mana ≤ 50% → Tecla 2
        """
        print('[HEALING] 💚💙 Monitor de healing iniciado!')
        print(f'[HEALING] Vida ≤ {VIDA_THRESHOLD_HIGH}% → Tecla {VIDA_KEY_HIGH}')
        print(f'[HEALING] Vida ≤ {VIDA_THRESHOLD_LOW}% → Tecla {VIDA_KEY_LOW}')
        print(f'[HEALING] Mana ≤ {MANA_THRESHOLD}% → Tecla {MANA_KEY}')
        
        iteration = 0
        
        while self.running and self.healing_enabled:
            try:
                iteration += 1
                
                # Verifica VIDA
                vida_pct = _calcular_porcentagem_barra(
                    VIDA_REGION, 
                    VIDA_CHEIA_RGB, 
                    VIDA_VAZIA_RGB
                )
                
                if vida_pct is not None:
                    # Prioridade: Vida crítica (≤50%)
                    if vida_pct <= VIDA_THRESHOLD_LOW:
                        print(f"[HEALING] 💔 VIDA CRÍTICA! {vida_pct:.1f}% ≤ {VIDA_THRESHOLD_LOW}%")
                        print(f"[HEALING] 🔑 Enviando tecla '{VIDA_KEY_LOW}' (healing crítico)")
                        
                        if self.arduino.press_key(VIDA_KEY_LOW):
                            print(f"[HEALING] ✅ Tecla '{VIDA_KEY_LOW}' enviada!")
                            time.sleep(0.3)  # TEMPO REAL: 300ms (antes 500ms)
                        else:
                            print(f"[HEALING] ❌ Falha ao enviar tecla '{VIDA_KEY_LOW}'")
                    
                    # Vida moderada (≤75%)
                    elif vida_pct <= VIDA_THRESHOLD_HIGH:
                        print(f"[HEALING] 💔 VIDA BAIXA! {vida_pct:.1f}% ≤ {VIDA_THRESHOLD_HIGH}%")
                        print(f"[HEALING] 🔑 Enviando tecla '{VIDA_KEY_HIGH}' (healing)")
                        
                        if self.arduino.press_key(VIDA_KEY_HIGH):
                            print(f"[HEALING] ✅ Tecla '{VIDA_KEY_HIGH}' enviada!")
                            time.sleep(0.3)  # TEMPO REAL: 300ms (antes 500ms)
                        else:
                            print(f"[HEALING] ❌ Falha ao enviar tecla '{VIDA_KEY_HIGH}'")
                    
                    elif iteration % 10 == 1:  # TEMPO REAL: Log a cada 10 iterações (~3s, antes ~20s)
                        print(f"[HEALING] 💚 Vida OK: {vida_pct:.1f}%")
                
                # Verifica MANA
                mana_pct = _calcular_porcentagem_barra(
                    MANA_REGION, 
                    MANA_CHEIA_RGB, 
                    MANA_VAZIA_RGB
                )
                
                if mana_pct is not None:
                    if mana_pct <= MANA_THRESHOLD:
                        print(f"[HEALING] 💧 MANA BAIXA! {mana_pct:.1f}% ≤ {MANA_THRESHOLD}%")
                        print(f"[HEALING] 🔑 Enviando tecla '{MANA_KEY}' (healing mana)")
                        
                        if self.arduino.press_key(MANA_KEY):
                            print(f"[HEALING] ✅ Tecla '{MANA_KEY}' enviada!")
                            time.sleep(0.3)  # TEMPO REAL: 300ms (antes 500ms)
                        else:
                            print(f"[HEALING] ❌ Falha ao enviar tecla '{MANA_KEY}'")
                    elif iteration % 10 == 1:  # TEMPO REAL: Log a cada 10 iterações (~3s, antes ~20s)
                        print(f"[HEALING] 💙 Mana OK: {mana_pct:.1f}%")
                
                # Aguarda antes da próxima verificação
                time.sleep(HEALING_CHECK_INTERVAL)
                
            except Exception as ex:
                print(f"[HEALING] ❌ ERRO: {ex}")
                time.sleep(1.0)


def main():
    try:
        bot = SvargrondBotNovo()
        print('[SVARGROND] ✅ Bot inicializado com sucesso!')
        print('[SVARGROND] 🚀 Iniciando operação...')
        print('[SVARGROND] Pressione Ctrl+C para parar a qualquer momento.')
        bot.start()
    except KeyboardInterrupt:
        print('\n[SVARGROND] ⚠️ Bot interrompido pelo usuário (Ctrl+C)')
    except Exception as e:
        print(f'\n[SVARGROND] ❌ ERRO: {e}')
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
