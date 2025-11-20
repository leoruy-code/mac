#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        ARDUINO CONTROLLER                                    ║
║                                                                              ║
║  Classe genérica para controlar Arduino Leonardo via Serial/HID             ║
║  - Comunicação serial (115200 baud)                                         ║
║  - Comandos de mouse (movimento absoluto/relativo, cliques)                 ║
║  - Comandos de teclado (teclas, texto)                                      ║
║  - Verificação de status                                                    ║
║                                                                              ║
║  Compatível com: bless.py, svargrond_novo.py, e outros bots                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import serial
import time
import pyautogui
from typing import Optional, Dict

class ArduinoController:
    """
    Controlador genérico para Arduino Leonardo (HID).
    
    Protocolo Serial:
    - Porta: COM16 (padrão, configurável)
    - Baud: 115200
    - Timeout: 1s
    
    Comandos suportados:
    - ST: Status
    - M x y: Move mouse (relativo)
    - AM x y: Move mouse (absoluto)
    - CL: Clique esquerdo
    - CR: Clique direito
    - K key: Pressiona tecla
    """
    
    # Configurações padrão
    DEFAULT_PORT = 'COM16'
    DEFAULT_BAUD = 115200
    DEFAULT_TIMEOUT = 1
    
    def __init__(self, port: str = DEFAULT_PORT, baudrate: int = DEFAULT_BAUD):
        """
        Inicializa controlador.
        
        Args:
            port: Porta serial (ex: 'COM16')
            baudrate: Taxa de transmissão (padrão: 115200)
        """
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        self.connected = False
        
    def connect(self) -> bool:
        """
        Estabelece conexão com Arduino.
        
        Returns:
            True se conectou com sucesso, False caso contrário
        """
        try:
            print(f"[ARDUINO] 🔌 Conectando em {self.port}...")
            
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.DEFAULT_TIMEOUT
            )
            
            # Aguarda Arduino resetar (importante!)
            time.sleep(3)
            
            # Testa conexão com comando STATUS
            response = self.send_command("ST")
            if response and (response.startswith('O') or response.startswith('STATUS')):
                self.connected = True
                print(f"[ARDUINO] ✅ Conectado! Status: {response}")
                return True
            else:
                print(f"[ARDUINO] ❌ Falha na comunicação. Resposta: {response}")
                return False
                
        except serial.SerialException as e:
            print(f"[ARDUINO] ❌ Erro ao conectar: {e}")
            return False
    
    def send_command(self, command: str) -> Optional[str]:
        """
        Envia comando ao Arduino e aguarda resposta.
        
        Args:
            command: Comando a enviar (ex: "AM 800 600")
        
        Returns:
            Resposta do Arduino ou None se erro
        """
        if not self.connected and command != "ST":
            print(f"[ARDUINO] ⚠️  Não conectado! Comando '{command}' ignorado")
            return None
        
        try:
            # Limpa buffer antes de enviar
            self.serial.reset_input_buffer()
            
            # Envia comando (adiciona \n automaticamente)
            self.serial.write(f"{command}\n".encode('ascii'))
            
            # Aguarda resposta (timeout: 600ms)
            RESPONSE_TIMEOUT = 0.6
            deadline = time.time() + RESPONSE_TIMEOUT
            
            while time.time() < deadline:
                if self.serial.in_waiting > 0:
                    response = self.serial.readline().decode('ascii').strip()
                    return response
                time.sleep(0.02)  # Verifica a cada 20ms
            
            # Timeout - sem resposta
            return None
            
        except Exception as e:
            print(f"[ARDUINO] ❌ Erro ao enviar '{command}': {e}")
            return None
    
    def move_absolute(self, x: int, y: int) -> bool:
        """
        Move mouse para coordenadas absolutas (AbsoluteMouse).
        
        Args:
            x, y: Coordenadas absolutas da tela
        
        Returns:
            True se sucesso, False se falha
        """
        response = self.send_command(f"AM {x} {y}")
        
        if response == 'O':
            return True
        else:
            print(f"[ARDUINO] ❌ Erro ao mover para ({x}, {y}): {response}")
            return False
    
    def move_relative(self, dx: int, dy: int) -> bool:
        """
        Move mouse relativamente (offset).
        
        Args:
            dx, dy: Deslocamento em pixels
        
        Returns:
            True se sucesso, False se falha
        """
        response = self.send_command(f"M {dx} {dy}")
        
        if response == 'O':
            return True
        else:
            print(f"[ARDUINO] ❌ Erro ao mover (+{dx}, +{dy}): {response}")
            return False
    
    def move_to(self, target_x: int, target_y: int) -> bool:
        """
        Move mouse até coordenada usando múltiplos passos relativos.
        Usado como fallback se move_absolute falhar.
        
        Args:
            target_x, target_y: Coordenadas finais
        
        Returns:
            True se chegou no alvo, False se falhou
        """
        MAX_STEP = 70
        MIN_STEP = 2
        STEP_FACTOR = 0.8
        TOLERANCE = 3
        MAX_ATTEMPTS = 80
        
        for attempt in range(MAX_ATTEMPTS):
            current_x, current_y = pyautogui.position()
            dx = target_x - current_x
            dy = target_y - current_y
            
            # Chegou no alvo?
            if abs(dx) <= TOLERANCE and abs(dy) <= TOLERANCE:
                return True
            
            # Calcula passo
            def calc_step(delta):
                if abs(delta) <= TOLERANCE:
                    return 0
                step = int(delta * STEP_FACTOR)
                step = max(min(step, MAX_STEP), -MAX_STEP)
                if abs(step) < MIN_STEP and delta != 0:
                    step = MIN_STEP if delta > 0 else -MIN_STEP
                return step
            
            step_x = calc_step(dx)
            step_y = calc_step(dy)
            
            # Move
            if not self.move_relative(step_x, step_y):
                return False
            
            time.sleep(0.02)
        
        print(f"[ARDUINO] ❌ Não conseguiu chegar em ({target_x}, {target_y})")
        return False
    
    def click(self, x: int, y: int, button: str = "left") -> bool:
        """
        Move mouse e clica em posição específica.
        
        Args:
            x, y: Coordenadas absolutas
            button: "left" ou "right"
        
        Returns:
            True se sucesso, False se falha
        """
        button_name = "ESQUERDO" if button == "left" else "DIREITO"
        
        # Move para posição
        if not self.move_absolute(x, y):
            # Fallback para movimento relativo
            if not self.move_to(x, y):
                return False
        
        time.sleep(0.05)  # Aguarda movimento
        
        # Delay extra para clique direito (mais estável)
        if button == "right":
            time.sleep(0.12)
        
        # Clica
        click_cmd = "CL" if button == "left" else "CR"
        response = self.send_command(click_cmd)
        
        if response == 'O':
            time.sleep(0.05)  # Delay pós-clique
            return True
        else:
            print(f"[ARDUINO] ❌ Erro ao clicar {button_name}: {response}")
            return False
    
    def press_key(self, key: str) -> bool:
        """
        Pressiona tecla especial.
        
        Args:
            key: Nome da tecla (ENTER, ESC, SPACE, etc.) ou caractere
        
        Returns:
            True se sucesso, False se falha
        """
        # Mapeamento de teclas especiais
        key_map = {
            "enter": "ENTER",
            "esc": "ESC",
            "tab": "TAB",
            "space": "SPACE",
        }
        
        key_command = key_map.get(key.lower(), key.upper())
        response = self.send_command(f"K {key_command}")
        
        if response == 'O':
            return True
        else:
            print(f"[ARDUINO] ❌ Erro ao enviar tecla '{key}': {response}")
            return False
    
    def type_text(self, text: str, delay: float = 0.1) -> bool:
        """
        Digita texto (letra por letra).
        
        Args:
            text: Texto a digitar
            delay: Delay entre teclas (segundos)
        
        Returns:
            True se sucesso, False se falha
        """
        for char in text:
            response = self.send_command(f"K {char}")
            if response != 'O':
                print(f"[ARDUINO] ❌ Erro ao digitar '{char}': {response}")
                return False
            time.sleep(delay)
        
        return True
    
    def check_status(self) -> Optional[Dict[str, bool]]:
        """
        Verifica status do Arduino.
        
        Returns:
            Dict com status ou None se erro
            {
                'ok': True/False,
                'paused': True/False,
                'running': True/False,
                'idle': True/False
            }
        """
        response = self.send_command("ST")
        
        if not response:
            return None
        
        # Interpreta resposta: "O,R" = OK, Running
        parts = response.split(',')
        if len(parts) >= 2:
            status = parts[0]  # O ou E
            state = parts[1]   # R, P, I
            
            return {
                'ok': status == 'O',
                'paused': state == 'P',
                'running': state == 'R',
                'idle': state == 'I'
            }
        
        return None
    
    def disconnect(self):
        """Fecha conexão serial."""
        if self.serial:
            print("[ARDUINO] 🔌 Desconectando...")
            self.serial.close()
            self.connected = False
            print("[ARDUINO] ✅ Desconectado!")


# Teste standalone
if __name__ == '__main__':
    import sys
    
    print("╔══════════════════════════════════════════════════════════╗")
    print("║          TESTE DO ARDUINO CONTROLLER                     ║")
    print("╚══════════════════════════════════════════════════════════╝\n")
    
    # Cria controlador
    arduino = ArduinoController(port='COM16', baudrate=115200)
    
    # Conecta
    if not arduino.connect():
        print("\n❌ Falha ao conectar! Verifique:")
        print("  1. Arduino está conectado na COM16?")
        print("  2. Firmware HID está instalado?")
        sys.exit(1)
    
    print("\n✅ Conectado com sucesso!\n")
    
    # Testes
    print("─" * 60)
    print("TESTE 1: Status")
    status = arduino.check_status()
    print(f"Status: {status}")
    
    print("\n" + "─" * 60)
    print("TESTE 2: Movimento absoluto (centro da tela)")
    arduino.move_absolute(960, 540)
    time.sleep(1)
    
    print("\n" + "─" * 60)
    print("TESTE 3: Tecla SPACE")
    arduino.press_key('SPACE')
    
    print("\n" + "─" * 60)
    print("TESTE 4: Digitar texto")
    arduino.type_text("hello", delay=0.1)
    
    print("\n" + "─" * 60)
    print("✅ Todos os testes concluídos!")
    
    # Desconecta
    arduino.disconnect()
