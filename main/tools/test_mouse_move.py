#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Arduino Mouse Movement

Script simples para testar movimento do mouse via Arduino.
Digite as coordenadas X,Y e o Arduino moverá o mouse para lá.
"""

import sys
from pathlib import Path

# Adiciona o diretório pai ao path para importar bless
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from bless import ArduinoController
import pyautogui

SERIAL_PORT = 'COM16'
BAUD_RATE = 115200


def main():
    print("=" * 70)
    print("TESTE DE MOVIMENTO DO MOUSE VIA ARDUINO")
    print("=" * 70)
    print()
    
    # Conecta ao Arduino
    arduino = ArduinoController(SERIAL_PORT, BAUD_RATE)
    
    print(f"Conectando ao Arduino em {SERIAL_PORT}...")
    if not arduino.connect():
        print("❌ ERRO: Não foi possível conectar ao Arduino!")
        print(f"Verifique se o Arduino está conectado na porta {SERIAL_PORT}")
        return 1
    
    print("✅ Arduino conectado com sucesso!\n")
    
    # Obtém tamanho da tela
    screen_w, screen_h = pyautogui.size()
    print(f"📺 Resolução da tela: {screen_w} x {screen_h}\n")
    
    try:
        while True:
            # Mostra posição atual
            current_x, current_y = pyautogui.position()
            print(f"📍 Posição atual do mouse: ({current_x}, {current_y})")
            print()
            
            # Pede coordenadas
            print("Digite as coordenadas de destino (ou 'q' para sair):")
            try:
                x_input = input("  X: ").strip()
                if x_input.lower() == 'q':
                    break
                
                y_input = input("  Y: ").strip()
                if y_input.lower() == 'q':
                    break
                
                target_x = int(x_input)
                target_y = int(y_input)
                
                # Valida coordenadas
                if target_x < 0 or target_x > screen_w:
                    print(f"⚠️  X deve estar entre 0 e {screen_w}")
                    continue
                
                if target_y < 0 or target_y > screen_h:
                    print(f"⚠️  Y deve estar entre 0 e {screen_h}")
                    continue
                
                print(f"\n🎯 Movendo mouse para ({target_x}, {target_y})...")
                print("   Tentando movimento ABSOLUTO primeiro...")
                
                # Tenta movimento absoluto
                if arduino.move_absolute(target_x, target_y):
                    print("   ✅ Movimento absoluto bem-sucedido!")
                else:
                    print("   ⚠️  Movimento absoluto falhou. Tentando movimento RELATIVO...")
                    if arduino.move_to(target_x, target_y):
                        print("   ✅ Movimento relativo bem-sucedido!")
                    else:
                        print("   ❌ Movimento relativo também falhou!")
                
                # Verifica posição final
                final_x, final_y = pyautogui.position()
                error_x = abs(final_x - target_x)
                error_y = abs(final_y - target_y)
                
                print(f"\n📊 Resultado:")
                print(f"   Alvo:     ({target_x}, {target_y})")
                print(f"   Final:    ({final_x}, {final_y})")
                print(f"   Erro X:   {error_x} pixels")
                print(f"   Erro Y:   {error_y} pixels")
                
                if error_x <= 3 and error_y <= 3:
                    print("   ✅ Precisão excelente!")
                elif error_x <= 10 and error_y <= 10:
                    print("   ⚠️  Precisão aceitável")
                else:
                    print("   ❌ Precisão ruim - considere recalibrar")
                
                print("\n" + "-" * 70 + "\n")
                
            except ValueError:
                print("❌ Erro: Digite apenas números inteiros!\n")
                continue
            except KeyboardInterrupt:
                print("\n\n⏹️  Interrompido pelo usuário")
                break
    
    finally:
        print("\n🔌 Desconectando Arduino...")
        arduino.disconnect()
        print("👋 Até logo!\n")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
