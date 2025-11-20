#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EasyOCR Combat Detector
Detecta combate usando EasyOCR - mais rápido e leve que PaddleOCR!
"""

import time
import signal
from typing import List, Tuple, Optional
import pyautogui
import easyocr
import numpy as np


class EasyOCRCombatDetector:
    """
    Detector de combate usando EasyOCR.
    
    Vantagens sobre PaddleOCR:
    - ✅ Carrega MUITO mais rápido (~3-5s vs ~30s)
    - ✅ Menos dependências
    - ✅ Melhor suporte para inglês
    - ✅ API mais simples
    """
    
    def __init__(self, languages=['en'], gpu=False, verbose=False):
        """
        Inicializa o detector EasyOCR.
        
        Args:
            languages: Lista de idiomas (padrão: ['en'])
            gpu: Usar GPU se disponível (padrão: False - CPU é rápido o suficiente!)
            verbose: Mostrar logs de inicialização (padrão: False)
        """
        print("[EASYOCR] 🔄 Inicializando EasyOCR...")
        start_time = time.time()
        
        try:
            self.reader = easyocr.Reader(
                languages, 
                gpu=gpu,
                verbose=verbose,
                download_enabled=True  # Baixa modelos se necessário
            )
            
            elapsed = time.time() - start_time
            print(f"[EASYOCR] ✅ Inicializado em {elapsed:.2f}s!")
            print(f"[EASYOCR] 🌍 Idiomas: {languages}")
            print(f"[EASYOCR] 🖥️  GPU: {'Sim' if gpu else 'Não (CPU)'}")
            
        except Exception as e:
            print(f"[EASYOCR] ❌ Erro ao inicializar: {e}")
            raise
    
    def read_text_from_region(
        self, 
        region: Tuple[int, int, int, int],
        min_confidence: float = 0.3,
        debug: bool = False,
        save_debug_image: bool = False
    ) -> List[Tuple[str, float]]:
        """
        Lê texto de uma região da tela usando EasyOCR.
        CAPTURA A TELA ATUAL - funciona com OBS, overlays, etc!
        
        Args:
            region: (left, top, width, height)
            min_confidence: Confiança mínima (0-1)
            debug: Mostrar logs de debug
            save_debug_image: Salvar imagem capturada para debug
        
        Returns:
            Lista de tuplas (texto, confiança)
        """
        try:
            # 🔥 CAPTURA DIRETA DA TELA - funciona com OBS/overlay!
            # Usa PIL ImageGrab que captura EXATAMENTE o que você vê no monitor
            from PIL import ImageGrab
            
            # Calcula bbox (left, top, right, bottom)
            left, top, width, height = region
            right = left + width
            bottom = top + height
            bbox = (left, top, right, bottom)
            
            # Captura a região exata da tela
            screenshot = ImageGrab.grab(bbox=bbox)
            
            # Salva imagem para debug (se solicitado)
            if save_debug_image:
                debug_path = "debug_ocr_capture.png"
                screenshot.save(debug_path)
                print(f"[DEBUG] 💾 Imagem salva em: {debug_path}")
            
            # Converte PIL Image para numpy array (formato que EasyOCR espera)
            img_array = np.array(screenshot)
            
            # OCR (COM PROTEÇÃO CONTRA SIGINT SPURIOUS)
            if debug:
                print(f"[EASYOCR] 🔍 Lendo região {region}...")
            
            # 🔧 CORREÇÃO: Ignora SIGINT durante readtext (Windows envia sinais spurious)
            original_handler = signal.signal(signal.SIGINT, signal.SIG_IGN)
            try:
                start = time.time()
                results = self.reader.readtext(img_array, detail=1)  # detail=1 retorna bbox + texto + confiança
                elapsed = time.time() - start
            finally:
                # Restaura handler original
                signal.signal(signal.SIGINT, original_handler)
            
            # Processa resultados
            texts = []
            for detection in results:
                # detection = (bbox, texto, confiança)
                bbox, text, confidence = detection
                
                if confidence >= min_confidence:
                    texts.append((text.strip().lower(), confidence))
                    if debug:
                        print(f"[EASYOCR]   ✅ '{text}' (conf: {confidence:.2f})")
                elif debug:
                    print(f"[EASYOCR]   ⚪ '{text}' (conf: {confidence:.2f} < {min_confidence}) - IGNORADO")
            
            if debug:
                print(f"[EASYOCR] ⏱️  Tempo: {elapsed:.3f}s - {len(texts)} textos encontrados")
            
            return texts
            
        except Exception as e:
            if debug:
                print(f"[EASYOCR] ⚠️  Erro ao ler região: {e}")
            return []
    
    def is_in_combat(
        self,
        region: Tuple[int, int, int, int],
        monster_keywords: List[str] = None,
        min_confidence: float = 0.3,
        debug: bool = False
    ) -> bool:
        """
        Verifica se está em combate procurando palavras-chave na região.
        IGNORA "Battle List" - só considera NOMES DE INIMIGOS!
        
        Args:
            region: (left, top, width, height) - região do battle list
            monster_keywords: Lista de palavras que indicam combate
            min_confidence: Confiança mínima do OCR
            debug: Mostrar logs
        
        Returns:
            True se detectou combate, False caso contrário
        """
        if monster_keywords is None:
            # 🔥 APENAS NOMES DE INIMIGOS - SEM "battle" ou "list"!
            monster_keywords = [
                'wolf', 'winter', 'mammoth', 'badger', 'ice', 'golem', 
                'frost', 'giant', 'attacking', 'hp', 'monster', 'troll',
                'orc', 'rat', 'snake', 'spider', 'dwarf', 'bear'
            ]
        
        try:
            # Lê texto da região
            texts = self.read_text_from_region(region, min_confidence, debug)
            
            # 🔥 FILTRA "Battle List" - ignora completamente!
            filtered_texts = []
            for text, confidence in texts:
                # Ignora "battle" e "list" isolados ou juntos
                if 'battle' in text.lower() or 'list' in text.lower():
                    if debug:
                        print(f"[EASYOCR] ⚪ Ignorando '{text}' (título da lista, não é inimigo)")
                    continue  # PULA este texto
                filtered_texts.append((text, confidence))
            
            if debug and not filtered_texts:
                print(f"[EASYOCR] ℹ️  Nenhum texto após filtrar 'Battle List'")
            
            # Verifica se alguma palavra-chave foi encontrada nos textos FILTRADOS
            for text, confidence in filtered_texts:
                for keyword in monster_keywords:
                    if keyword.lower() in text.lower():
                        if debug:
                            print(f"[EASYOCR] ⚔️ COMBATE! Palavra '{keyword}' em '{text}' (conf: {confidence:.2f})")
                        return True
            
            if debug:
                print(f"[EASYOCR] ✅ SEM COMBATE (nenhum nome de inimigo encontrado)")
            return False
            
        except Exception as e:
            if debug:
                print(f"[EASYOCR] ⚠️  Erro ao verificar combate: {e}")
            return False
    
    def detect_monster_name(
        self,
        region: Tuple[int, int, int, int],
        min_confidence: float = 0.3,
        debug: bool = False
    ) -> Optional[str]:
        """
        Detecta o nome do monstro na região de battle.
        
        Returns:
            Nome do monstro ou None se não detectou
        """
        try:
            texts = self.read_text_from_region(region, min_confidence, debug)
            
            if not texts:
                return None
            
            # Retorna o texto com maior confiança
            best_text = max(texts, key=lambda x: x[1])
            
            if debug:
                print(f"[EASYOCR] 👾 Monstro detectado: '{best_text[0]}' (conf: {best_text[1]:.2f})")
            
            return best_text[0]
            
        except Exception as e:
            if debug:
                print(f"[EASYOCR] ⚠️  Erro ao detectar monstro: {e}")
            return None


def test_easyocr():
    """Teste rápido do EasyOCR."""
    print("\n" + "="*60)
    print("🧪 TESTE RÁPIDO - EASYOCR COMBAT DETECTOR")
    print("="*60)
    
    # Região de battle (do region_selector.py)
    BATTLE_REGION = (1191, 400, 174, 160)
    
    # Palavras-chave de combate
    KEYWORDS = [
        'wolf', 'winter', 'mammoth', 'badger', 'ice', 'golem',
        'frost', 'giant', 'attacking', 'battle', 'hp'
    ]
    
    print("\n📍 Região de battle:", BATTLE_REGION)
    print("🔑 Palavras-chave:", KEYWORDS)
    
    # Inicializa detector
    detector = EasyOCRCombatDetector(languages=['en'], gpu=False, verbose=False)
    
    print("\n⏳ Teste iniciando em 3 segundos...")
    print("   Entre em combate no jogo para testar!")
    time.sleep(3)
    
    # Loop de teste
    for i in range(5):
        print(f"\n[TESTE #{i+1}/5] Verificando combate...")
        
        in_combat = detector.is_in_combat(
            BATTLE_REGION,
            monster_keywords=KEYWORDS,
            min_confidence=0.3,
            debug=True  # Debug habilitado
        )
        
        if in_combat:
            print(f"[TESTE] ⚔️ EM COMBATE!")
            
            # Tenta detectar nome do monstro
            monster = detector.detect_monster_name(BATTLE_REGION, debug=True)
            if monster:
                print(f"[TESTE] 👾 Monstro: '{monster}'")
        else:
            print(f"[TESTE] ✅ SEM COMBATE")
        
        if i < 4:
            print("   ⏸️  Aguardando 2s para próximo teste...")
            time.sleep(2)
    
    print("\n" + "="*60)
    print("✅ TESTE CONCLUÍDO")
    print("="*60)


if __name__ == '__main__':
    test_easyocr()
