# ai_helper.py
from openai import OpenAI
from typing import List, Dict, Optional, Generator
import json
from IPython.display import display, Markdown, Code
from IPython.core.magic import register_line_cell_magic
"""
Modulo de AI para Jupyter lab

# Es necesario tener el server AI arrancado con el modelo deseado
# Cargar el helper (asegurar ruta correcta)
from genScripts.ai_helper import AINavigator, get_ai_instance

# Opción A: Instancia manual (más control)
ai = AINavigator(port=8080)

# Opción B: Instancia global (para magic commands)
ai = get_ai_instance(port=8080)

# Verificar modelo cargado
print(f"Modelo: {ai.model}")


"""
class AINavigator:
    """
    Cliente para Anaconda AI Navigator con interfaz cómoda
    """
    
    def __init__(self, port: int = 8080, model: Optional[str] = None):
        self.client = OpenAI(
            base_url=f"http://127.0.0.1:{port}/v1",
            api_key="not-needed"
        )
        self.model = model or self._get_default_model()
        self.conversation_history: List[Dict] = []
        
    def _get_default_model(self) -> str:
        """Obtiene el primer modelo disponible"""
        models = self.client.models.list()
        if not models.data:
            raise ConnectionError("No hay modelos disponibles en el servidor")
        return models.data[0].id
    
    def list_models(self) -> List[str]:
        """Lista todos los modelos disponibles"""
        return [m.id for m in self.client.models.list().data]
    
    def reset_conversation(self):
        """Limpia el historial de conversación"""
        self.conversation_history = []
        print("🗑️  Conversación reiniciada")
    
    def chat(self, 
             message: str, 
             system: Optional[str] = None, 
             temperature: float = 0.7,
             max_tokens: int = 2000,
             remember: bool = True) -> str:
        """
        Chat simple o con memoria de conversación
        """
        messages = []
        
        if system:
            messages.append({"role": "system", "content": system})
        
        if remember and self.conversation_history:
            messages.extend(self.conversation_history)
        
        messages.append({"role": "user", "content": message})
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        reply = response.choices[0].message.content
        
        if remember:
            self.conversation_history.append({"role": "user", "content": message})
            self.conversation_history.append({"role": "assistant", "content": reply})
        
        return reply
    
    def chat_stream(self, 
                    message: str, 
                    system: Optional[str] = None,
                    temperature: float = 0.7) -> Generator[str, None, None]:
        """
        Chat con streaming (respuesta en tiempo real)
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": message})
        
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            stream=True
        )
        
        full_response = ""
        for chunk in stream:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response += content
                yield content
        
        # Guardar en historial
        self.conversation_history.append({"role": "user", "content": message})
        self.conversation_history.append({"role": "assistant", "content": full_response})
    
    def code(self, description: str, language: str = "python", explain: bool = False) -> str:
        """
        Especializado para generar código
        
        Args:
            description: Qué debe hacer el código
            language: Lenguaje de programación
            explain: Si True, incluye explicaciones. Si False, solo código.
        """
        if explain:
            system = f"""Eres un experto en {language}. Proporciona código bien documentado 
            con comentarios explicativos. Incluye ejemplos de uso."""
        else:
            system = f"""Eres un experto en {language}. Responde ÚNICAMENTE con el código, 
            sin markdown, sin explicaciones, sin bloques de código. Solo el código puro."""
        
        return self.chat(description, system=system, temperature=0.2, remember=False)
    
    def explain(self, code: str, detail: str = "medio") -> str:
        """
        Explica código proporcionado
        
        detail: "bajo", "medio", "alto"
        """
        levels = {
            "bajo": "simple, para alguien sin experiencia técnica", 
            "medio": "técnico pero claro, con ejemplos", 
            "alto": "muy detallado, analizando complejidad y mejores prácticas"
        }
        level = levels.get(detail, levels["medio"])
        
        prompt = f"Explica el siguiente código de forma {level}:\n\n```{code}```"
        return self.chat(prompt, system="Eres un experto en programación.", remember=False)
    
    def review(self, code: str) -> str:
        """
        Revisa código y sugiere mejoras
        """
        prompt = f"""Revisa el siguiente código y proporciona:
        1. Posibles bugs o errores
        2. Sugerencias de mejora (rendimiento, legibilidad)
        3. Mejores prácticas aplicables
        
        Código:
        ```{code}```
        """
        return self.chat(prompt, system="Eres un senior developer experto en code review.", remember=False)
    
    def debug(self, error: str, code: Optional[str] = None) -> str:
        """
        Ayuda a depurar errores
        """
        context = f"\nCódigo relacionado:\n```{code}```" if code else ""
        prompt = f"Error: {error}{context}\n\n¿Cuál es la causa y cómo solucionarlo?"
        
        return self.chat(prompt, system="Eres un experto en depuración.", remember=False)
    
    def show_history(self):
        """Muestra el historial de conversación actual"""
        if not self.conversation_history:
            print("No hay historial de conversación.")
            return
        
        for msg in self.conversation_history:
            role = "🧑" if msg["role"] == "user" else "🤖"
            print(f"{role}: {msg['content'][:200]}{'...' if len(msg['content']) > 200 else ''}\n")


# Instancia global para magic commands
_ai_instance = None

def get_ai_instance(port=8080):
    global _ai_instance
    if _ai_instance is None:
        _ai_instance = AINavigator(port=port)
    return _ai_instance


# Magic Commands
# En tu ai_helper.py, cambia los registros de magic commands por estos:

try:
    from IPython import get_ipython
    
    @register_line_cell_magic
    def localai(line, cell=None):
        """
        Tu IA local (Anaconda AI Navigator)
        
        Uso:
        %localai pregunta simple
        %%localai
        pregunta larga
        """
        ai = get_ai_instance()
        prompt = cell if cell else line
        
        if not prompt.strip():
            print("❌ Ej: %localai qué es Python?")
            return
        
        print("🤖 [LOCAL] Pensando...\n")
        response = ai.chat(prompt)
        display(Markdown(response))
    
    @register_line_cell_magic
    def localcode(line, cell=None):
        """Genera código con tu IA local"""
        ai = get_ai_instance()
        prompt = cell if cell else line
        
        if not prompt.strip():
            print("❌ Ej: %localcode función ordenar lista")
            return
        
        print("💻 [LOCAL] Generando código...\n")
        code = ai.code(prompt)
        display(Markdown(f"```python\n{code}\n```"))
    
    @register_line_cell_magic
    def localexplain(line, cell=None):
        """Explica código con tu IA local"""
        ai = get_ai_instance()
        code = cell if cell else line
        
        if not code.strip():
            print("❌ Proporciona código")
            return
        
        print("📖 [LOCAL] Analizando...\n")
        explanation = ai.explain(code)
        display(Markdown(explanation))
    
    @register_line_cell_magic
    def localstream(line, cell=None):
        """Streaming con tu IA local"""
        ai = get_ai_instance()
        prompt = cell if cell else line
        
        print("🤖 [LOCAL] ", end="", flush=True)
        for chunk in ai.chat_stream(prompt):
            print(chunk, end="", flush=True)
        print()
    
    @register_line_cell_magic
    def localreset(line):
        """Reinicia conversación local"""
        ai = get_ai_instance()
        ai.reset_conversation()
    
    print("✅ Magic commands LOCALES registrados:")
    print("   %localai, %%localai, %localcode, %%localcode, %localexplain, %%localexplain, %localstream, %localreset")
    print("   (Jupyter AI usará %ai, %%ai para APIs en la nube)")
    
except ImportError:
    pass
    

# Widget interactivo
def chat_widget(ai_instance=None, port=8080, 
                input_height='100px',      # Altura del área de entrada
                input_width='85%',         # Ancho del área de entrada
                chat_height='500px',       # Altura del historial de chat
                chat_width='100%'):        # Ancho del historial
    """
    Crea una interfaz de chat interactiva en JupyterLab
    
    Parámetros de tamaño:
        input_height: '60px', '100px', '150px', etc.
        input_width: '85%', '100%', '800px', etc.
        chat_height: '300px', '500px', '800px', etc.
        chat_width: '100%', '90%', '1200px', etc.
    """
    try:
        import ipywidgets as widgets
        from IPython.display import display, Markdown
    except ImportError as e:
        raise ImportError("Se requiere ipywidgets. Instala con: pip install ipywidgets") from e
    
    ai = ai_instance or get_ai_instance(port)
    
    # Área de mensajes (chat histórico)
    output = widgets.Output(
        layout=widgets.Layout(
            width=chat_width,
            height=chat_height,
            border='2px solid #007acc',
            padding='10px',
            overflow='auto',
            background_color='#f8f9fa'
        )
    )
    
    # Input de texto (área de entrada)
    input_box = widgets.Textarea(
        placeholder='Escribe tu mensaje aquí...\n(Shift+Enter para nueva línea)',
        layout=widgets.Layout(
            width=input_width,
            height=input_height
        )
    )
    
    send_btn = widgets.Button(
        description='Enviar',
        button_style='primary',
        icon='paper-plane',
        layout=widgets.Layout(width='12%', height=input_height)
    )
    
    clear_btn = widgets.Button(
        description='Limpiar Chat',
        button_style='warning',
        icon='trash',
        layout=widgets.Layout(width='15%', height='35px')
    )
    
    status_label = widgets.Label(value="✅ Listo")
    
    def on_send(_):
        msg = input_box.value.strip()
        if not msg:
            return
        
        # Deshabilitar mientras procesa
        send_btn.disabled = True
        status_label.value = "🤖 Pensando..."
        
        try:
            with output:
                display(Markdown(f"**🧑 Tú:** {msg}"))
                print("**🤖 IA:** ", end="", flush=True)
                
                # Streaming de respuesta
                full_response = ""
                for chunk in ai.chat_stream(msg):
                    print(chunk, end="", flush=True)
                    full_response += chunk
                
                print("\n\n---\n")
            
            input_box.value = ""
            
        except Exception as e:
            with output:
                print(f"\n❌ Error: {e}\n")
        
        finally:
            send_btn.disabled = False
            status_label.value = "✅ Listo"
    
    def on_clear(_):
        output.clear_output()
        ai.reset_conversation()
        with output:
            print("🗑️ Conversación reiniciada\n")
    
    # Eventos
    send_btn.on_click(on_send)
    clear_btn.on_click(on_clear)
    
    # Enviar con Enter (Shift+Enter para nueva línea)
    def on_keypress(change):
        if change['type'] == 'keydown' and change['key'] == 'Enter' and not change['shiftKey']:
            on_send(None)
    
    # Layout
    controls = widgets.HBox([input_box, send_btn])
    toolbar = widgets.HBox([clear_btn, status_label])
    
    display(widgets.VBox([
        toolbar,
        output,
        controls
    ]))
    

def chat_widget_resizable(ai_instance=None, port=8080):
    """
    Widget con controles de tamaño interactivos
    """
    try:
        import ipywidgets as widgets
        from IPython.display import display, Markdown, clear_output
    except ImportError as e:
        raise ImportError("Se requiere ipywidgets") from e
    
    ai = ai_instance or get_ai_instance(port)
    
    # Controles de tamaño
    chat_height_slider = widgets.IntSlider(
        value=400, min=200, max=1000, step=50,
        description='Chat:', continuous_update=False
    )
    
    input_height_slider = widgets.IntSlider(
        value=80, min=40, max=300, step=10,
        description='Input:', continuous_update=False
    )
    
    apply_btn = widgets.Button(description='Aplicar', button_style='success')
    
    # Contenedor principal (se actualizará)
    main_container = widgets.VBox()
    
    def build_interface(chat_h, input_h):
        output = widgets.Output(
            layout=widgets.Layout(
                width='100%',
                height=f'{chat_h}px',
                border='2px solid #007acc',
                padding='10px',
                overflow='auto'
            )
        )
        
        input_box = widgets.Textarea(
            placeholder='Escribe aquí...',
            layout=widgets.Layout(width='85%', height=f'{input_h}px')
        )
        
        send_btn = widgets.Button(
            description='Enviar', 
            button_style='primary',
            layout=widgets.Layout(width='12%', height=f'{input_h}px')
        )
        
        clear_btn = widgets.Button(description='Limpiar', button_style='warning')
        
        # Lógica de eventos
        def on_send(_):
            msg = input_box.value.strip()
            if not msg: return
            
            with output:
                display(Markdown(f"**🧑 Tú:** {msg}"))
                print("**🤖 IA:** ", end="", flush=True)
                
                for chunk in ai.chat_stream(msg):
                    print(chunk, end="", flush=True)
                print("\n\n---\n")
            
            input_box.value = ""
        
        def on_clear(_):
            output.clear_output()
        
        send_btn.on_click(on_send)
        clear_btn.on_click(on_clear)
        
        return widgets.VBox([
            widgets.HBox([clear_btn]),
            output,
            widgets.HBox([input_box, send_btn])
        ])
    
    def on_apply(_):
        # Reconstruir con nuevos tamaños
        new_interface = build_interface(
            chat_height_slider.value, 
            input_height_slider.value
        )
        main_container.children = [new_interface]
    
    apply_btn.on_click(on_apply)
    
    # Construir inicial
    on_apply(None)
    
    # Panel de controles
    controls = widgets.HBox([
        chat_height_slider, 
        input_height_slider, 
        apply_btn
    ])
    
    display(widgets.VBox([controls, main_container]))