#pyt#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seletor de região SIMPLES - sem preview
Funciona com overlay/OBS - você desenha diretamente na tela
"""

import tkinter as tk
from tkinter import simpledialog, messagebox
import json
from pathlib import Path

class SimpleRegionSelector:
    def __init__(self):
        self.regions = {}
        self.load_existing_regions()
        
        # Janela principal (escondida)
        self.root = tk.Tk()
        self.root.withdraw()  # Esconde janela
        
    def load_existing_regions(self):
        """Carrega regiões salvas anteriormente."""
        regions_file = Path("saved_regions.json")
        if regions_file.exists():
            try:
                with open(regions_file, 'r') as f:
                    self.regions = json.load(f)
                print(f"✅ Regiões carregadas: {list(self.regions.keys())}")
            except:
                self.regions = {}
    
    def save_regions(self):
        """Salva regiões em JSON."""
        with open("saved_regions.json", 'w') as f:
            json.dump(self.regions, f, indent=2)
        print(f"💾 Regiões salvas em saved_regions.json")
    
    def select_region(self, name: str):
        """
        Seleciona uma região desenhando na tela.
        Retorna: (left, top, width, height)
        """
        print(f"\n📐 Selecionando região: '{name}'")
        print("   1. Clique e segure no CANTO SUPERIOR ESQUERDO")
        print("   2. Arraste até o CANTO INFERIOR DIREITO")
        print("   3. Solte o mouse")
        
        # Janela transparente em tela cheia
        selector = tk.Toplevel(self.root)
        selector.attributes('-fullscreen', True)
        selector.attributes('-alpha', 0.3)  # Semi-transparente
        selector.attributes('-topmost', True)  # Sempre no topo
        selector.configure(bg='black')
        
        # Canvas para desenhar
        canvas = tk.Canvas(selector, cursor='crosshair', bg='black', highlightthickness=0)
        canvas.pack(fill='both', expand=True)
        
        # Variáveis para armazenar coordenadas
        self.start_x = None
        self.start_y = None
        self.end_x = None
        self.end_y = None
        self.rect = None
        
        def on_mouse_down(event):
            self.start_x = event.x
            self.start_y = event.y
        
        def on_mouse_drag(event):
            # Atualiza retângulo enquanto arrasta
            if self.rect:
                canvas.delete(self.rect)
            self.rect = canvas.create_rectangle(
                self.start_x, self.start_y, event.x, event.y,
                outline='red', width=3
            )
        
        def on_mouse_up(event):
            self.end_x = event.x
            self.end_y = event.y
            selector.quit()
        
        # Bind eventos do mouse
        canvas.bind('<Button-1>', on_mouse_down)
        canvas.bind('<B1-Motion>', on_mouse_drag)
        canvas.bind('<ButtonRelease-1>', on_mouse_up)
        
        # Texto de instruções
        canvas.create_text(
            selector.winfo_screenwidth() // 2,
            50,
            text=f"Selecione a região: {name}\n(Clique e arraste)",
            fill='white',
            font=('Arial', 24, 'bold')
        )
        
        # Inicia loop
        selector.mainloop()
        selector.destroy()
        
        # Calcula região
        if self.start_x and self.end_x:
            left = min(self.start_x, self.end_x)
            top = min(self.start_y, self.end_y)
            right = max(self.start_x, self.end_x)
            bottom = max(self.start_y, self.end_y)
            width = right - left
            height = bottom - top
            
            region = (left, top, width, height)
            
            print(f"✅ Região selecionada:")
            print(f"   left={left}, top={top}, width={width}, height={height}")
            print(f"   bbox=({left}, {top}, {right}, {bottom})")
            
            return region
        else:
            print("❌ Seleção cancelada")
            return None
    
    def run(self):
        """Menu principal."""
        print("\n" + "="*60)
        print("📐 SELETOR DE REGIÃO SIMPLES")
        print("="*60)
        print("\nRegiões existentes:")
        if self.regions:
            for name, coords in self.regions.items():
                print(f"  - {name}: {coords}")
        else:
            print("  (nenhuma)")
        
        print("\n⚙️  MENU:")
        print("  1. Selecionar região VIDA (barra de vida)")
        print("  2. Selecionar região MANA (barra de mana)")
        print("  3. Selecionar região BATTLE (lista de inimigos)")
        print("  4. Selecionar região FLAGS (área de flags)")
        print("  5. Selecionar região CUSTOM (personalizada)")
        print("  6. Ver regiões salvas")
        print("  7. Sair")
        
        while True:
            choice = input("\nEscolha uma opção (1-7): ").strip()
            
            if choice == '1':
                region = self.select_region('vida')
                if region:
                    self.regions['vida'] = list(region)
                    self.save_regions()
            
            elif choice == '2':
                region = self.select_region('mana')
                if region:
                    self.regions['mana'] = list(region)
                    self.save_regions()
            
            elif choice == '3':
                region = self.select_region('battle')
                if region:
                    self.regions['battle'] = list(region)
                    self.save_regions()
            
            elif choice == '4':
                region = self.select_region('flags')
                if region:
                    self.regions['flags'] = list(region)
                    self.save_regions()
            
            elif choice == '5':
                name = input("Nome da região: ").strip()
                if name:
                    region = self.select_region(name)
                    if region:
                        self.regions[name] = list(region)
                        self.save_regions()
            
            elif choice == '6':
                print("\n📋 Regiões salvas:")
                if self.regions:
                    for name, coords in self.regions.items():
                        print(f"  {name}: {coords}")
                else:
                    print("  (nenhuma)")
            
            elif choice == '7':
                print("\n👋 Saindo...")
                break
            
            else:
                print("❌ Opção inválida!")
        
        self.root.destroy()


if __name__ == '__main__':
    selector = SimpleRegionSelector()
    selector.run()
