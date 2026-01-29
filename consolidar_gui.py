"""
Interfaz gráfica para el consolidador de archivos XML ONIX.
Solo requiere doble clic para ejecutar.
"""

import tkinter as tk
from tkinter import messagebox, scrolledtext
import sys
import os
from pathlib import Path
import threading

# Obtener el directorio base (funciona tanto para script como para ejecutable)
def get_base_path():
    """Retorna el directorio base donde está el ejecutable o el script"""
    if getattr(sys, 'frozen', False):
        # Si está empaquetado con PyInstaller
        return Path(sys.executable).parent
    else:
        # Si es un script normal
        return Path(__file__).parent

BASE_PATH = get_base_path()

# Importar la función principal del script consolidador
sys.path.insert(0, str(BASE_PATH))
import consolidar_xml


class ConsolidadorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Consolidador XML ONIX")
        self.root.geometry("700x500")
        self.root.resizable(True, True)

        # Configurar colores
        bg_color = "#f0f0f0"
        self.root.configure(bg=bg_color)

        # Título
        titulo = tk.Label(
            root,
            text="🔄 Consolidador de Archivos XML ONIX",
            font=("Arial", 16, "bold"),
            bg=bg_color,
            fg="#2c3e50"
        )
        titulo.pack(pady=20)

        # Instrucciones
        instrucciones = tk.Label(
            root,
            text="Coloca los archivos XML en la carpeta 'Procesar' y presiona el botón",
            font=("Arial", 10),
            bg=bg_color,
            fg="#34495e"
        )
        instrucciones.pack(pady=5)

        # Frame para botones
        frame_botones = tk.Frame(root, bg=bg_color)
        frame_botones.pack(pady=20)

        # Botón para abrir carpeta Procesar
        btn_abrir = tk.Button(
            frame_botones,
            text="📁 Abrir carpeta 'Procesar'",
            command=self.abrir_carpeta_procesar,
            font=("Arial", 11),
            bg="#3498db",
            fg="white",
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2"
        )
        btn_abrir.pack(side=tk.LEFT, padx=10)

        # Botón principal
        self.btn_consolidar = tk.Button(
            frame_botones,
            text="▶️ Consolidar Archivos XML",
            command=self.consolidar,
            font=("Arial", 11, "bold"),
            bg="#27ae60",
            fg="white",
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2"
        )
        self.btn_consolidar.pack(side=tk.LEFT, padx=10)

        # Área de texto para mostrar el output
        frame_output = tk.Frame(root, bg=bg_color)
        frame_output.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

        tk.Label(
            frame_output,
            text="Registro de actividad:",
            font=("Arial", 10, "bold"),
            bg=bg_color,
            anchor="w"
        ).pack(anchor="w")

        self.text_output = scrolledtext.ScrolledText(
            frame_output,
            width=80,
            height=15,
            font=("Consolas", 9),
            bg="#2c3e50",
            fg="#ecf0f1",
            insertbackground="white"
        )
        self.text_output.pack(fill=tk.BOTH, expand=True)

        # Botón para abrir carpeta Procesados
        btn_ver_resultados = tk.Button(
            root,
            text="📂 Ver archivos procesados",
            command=self.abrir_carpeta_procesados,
            font=("Arial", 10),
            bg="#95a5a6",
            fg="white",
            padx=15,
            pady=8,
            cursor="hand2"
        )
        btn_ver_resultados.pack(pady=10)

        # Redirigir stdout para capturar prints
        self.redirigir_output()

        # Mensaje inicial
        self.escribir("✅ Sistema listo. Coloca tus archivos XML en la carpeta 'Procesar' y presiona el botón.\n\n")

    def redirigir_output(self):
        """Redirige sys.stdout para capturar los prints del script"""
        class OutputRedirector:
            def __init__(self, text_widget):
                self.text_widget = text_widget

            def write(self, string):
                self.text_widget.insert(tk.END, string)
                self.text_widget.see(tk.END)
                self.text_widget.update()

            def flush(self):
                pass

        sys.stdout = OutputRedirector(self.text_output)
        sys.stderr = OutputRedirector(self.text_output)

    def escribir(self, mensaje):
        """Escribe un mensaje en el área de texto"""
        self.text_output.insert(tk.END, mensaje)
        self.text_output.see(tk.END)
        self.text_output.update()

    def abrir_carpeta_procesar(self):
        """Abre la carpeta Procesar en el explorador"""
        ruta = BASE_PATH / "Procesar"
        ruta.mkdir(exist_ok=True)
        os.startfile(ruta)

    def abrir_carpeta_procesados(self):
        """Abre la carpeta Procesados en el explorador"""
        ruta = BASE_PATH / "Procesados"
        if ruta.exists():
            os.startfile(ruta)
        else:
            messagebox.showwarning("Aviso", "Aún no hay archivos procesados")

    def consolidar(self):
        """Ejecuta el proceso de consolidación en un hilo separado"""
        self.text_output.delete(1.0, tk.END)
        self.btn_consolidar.config(state=tk.DISABLED, text="⏳ Procesando...")

        def ejecutar():
            try:
                consolidar_xml.consolidar_archivos_xml()
                self.root.after(100, lambda: messagebox.showinfo(
                    "Éxito",
                    "¡Archivos consolidados exitosamente!\n\nRevisa la carpeta 'Procesados'"
                ))
            except Exception as e:
                self.root.after(100, lambda: messagebox.showerror(
                    "Error",
                    f"Ocurrió un error:\n\n{str(e)}"
                ))
            finally:
                self.root.after(100, lambda: self.btn_consolidar.config(
                    state=tk.NORMAL,
                    text="▶️ Consolidar Archivos XML"
                ))

        # Ejecutar en hilo separado para no bloquear la UI
        thread = threading.Thread(target=ejecutar, daemon=True)
        thread.start()


if __name__ == "__main__":
    root = tk.Tk()
    app = ConsolidadorGUI(root)
    root.mainloop()
