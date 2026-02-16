# ai_helper.py
import os
from openai import OpenAI
from typing import List, Dict, Optional, Generator
import json
import threading
"""
Módulo de AI para Jupyter Lab - Integración con Anaconda AI Navigator

INSTALACIÓN Y CONFIGURACIÓN:
---------------------------
1. Tener Anaconda AI Navigator abierto con el modelo cargado (puerto 8080 por defecto)
2. Instalar dependencias: pip install openai ipywidgets
3. Guardar este archivo en tu directorio de trabajo (ej: ai_helper.py)

CARGA DEL MÓDULO:
----------------
Importar el módulo (registra automáticamente los magic commands)
from pkmetrics.llm.ai_helper import AINavigator, get_ai_instance, chat_widget, switch_model

Crear instancia
ai = get_ai_instance(port=8080)

Verificar modelo cargado
print(f"Modelo: {ai.model}")
Output: Modelo: C:...Gemma-7B_Q4_K_M.gguf

EJEMPLOS DE USO - MÉTODOS DIRECTOS:
------------------------------------

1. Chat simple
respuesta = ai.chat("¿Qué es Python?")
print(respuesta)
Output: Python es un lenguaje de programación interpretado, de alto nivel...

2. Chat con contexto (memoria de conversación)
ai.chat("Mi nombre es Carlos")
ai.chat("¿Cómo me llamo?")  
Output: Te llamas Carlos.

3. Chat con system prompt personalizado
respuesta = ai.chat(
    "Explica recursividad",
    system="Eres un profesor de universidad. Usa analogías simples.",
    remember = False # Evita contaminación con preguntas previas
)

4. Generar código
codigo = ai.code("Función para calcular factorial")
print(codigo)
Output: def factorial(n):
             if n <= 1:
                 return 1
             return n * factorial(n - 1)

5. Generar código con explicaciones
codigo = ai.code("Clase para manejar CSV", explain=True)

6. Explicar código existente
mi_codigo = "
def memoize(f):
    cache = {}
    def wrapper(*args):
        if args not in cache:
            cache[args] = f(*args)
        return cache[args]
    return wrapper
"
explicacion = ai.explain(mi_codigo, detail="medio")  # "bajo", "medio", "alto"

7. Revisar código (code review)
sugerencias = ai.review(mi_codigo)

8. Depurar errores
ai.debug("KeyError: 'usuario'", code="config['usuario']")

9. Streaming (respuesta en tiempo real)
for fragmento in ai.chat_stream("Cuéntame un chiste"):
    print(fragmento, end="")

10. Ver historial de conversación
ai.show_history()

11. Limpiar historial
ai.reset_conversation()

EJEMPLOS - MAGIC COMMANDS (%):
------------------------------

Chat rápido (una línea)
%localai ¿Qué es un decorador en Python?

Chat multilínea
%%localai
Explica la diferencia entre:
- Listas
- Tuplas  
- Conjuntos (sets)
- Diccionarios

Generar código
%localcode función que ordene una lista de diccionarios por una clave

Código complejo multilínea
%%localcode
Crea una clase DatabaseConnection que:
- Use context managers (with)
- Maneje reintentos automáticos
- Loguee errores
- Soporte SQLite y PostgreSQL

Explicar código
%%localexplain
def fibonacci(n):
    if n <= 1: return n
    return fibonacci(n-1) + fibonacci(n-2)

Streaming
%localstream escribe un poema sobre programación

Reiniciar conversación
%localreset

EJEMPLOS - WIDGET INTERACTIVO:
------------------------------

Widget básico (tamaño por defecto)
chat_widget(ai)

Widget personalizado (tamaños grandes)
chat_widget(
    ai, 
    input_height='150px',      # Área de entrada más alta
    chat_height='700px',       # Historial más grande
    chat_width='1200px'        # Ancho fijo
)

Widget con controles deslizantes (ajustable en caliente)
chat_widget_resizable(ai)


FLUJO DE TRABAJO TÍPICO:
------------------------

Sesión de desarrollo:
from pkmetrics.llm.ai_helper import AINavigator, chat_widget
ai = AINavigator(port=8080)

Paso 1: Pedir explicación de un concepto
concepto = ai.chat("¿Qué es el patrón Singleton?")

Paso 2: Pedir implementación
codigo = ai.code("Implementa Singleton en Python con thread-safety")

Paso 3: Revisar el código
review = ai.review(codigo)

Paso 4: Modificar según sugerencias
codigo_mejorado = ai.chat(
    f"Mejora este código según: {review}",
    system="Eres un experto en Python"
)

Paso 5: Abrir widget para iteración continua
chat_widget(ai)

CAMBIO DE MODELO EN TIEMPO DE EJECUCIÓN:
----------------------------------------
# 1. Cambia el modelo en Anaconda AI Navigator (GUI)
#    - Detén el servidor actual
#    - Selecciona el nuevo modelo (Llama 3 o DeepSeek-Coder)
#    - Inicia el servidor

# 1. Arrancas Llama 3 en AI Navigator
ai = get_ai_instance(8080)
ai.chat("Hola")  # Usa Llama 3

# 2. Cambias a DeepSeek-Coder en AI Navigator (GUI)
ai = switch_model(8080)
ai.code("función suma")  # Usa DeepSeek-Coder

# 3. Vuelves a Llama 3 en AI Navigator (GUI)
ai = switch_model(8080)
ai.chat("¿Qué tal?")  # Vuelve a usar Llama 3


COMBINACIÓN CON JUPYTER AI (NUBE):
----------------------------------

Local (privado, datos sensibles)
%localai analiza este código bancario confidencial

Nube (cuando necesitas más potencia)
%%ai openai-chat:gpt-4
Optimiza este algoritmo de machine learning para producción
[código público de GitHub]


NOTAS IMPORTANTES:
-----------------
- Los magic commands %local* son para tu modelo LOCAL (Gemma)
- Jupyter AI usa %ai, %%ai para APIs en la nube (OpenAI, etc.)
- El widget tiene botón STOP (rojo) para cancelar generaciones largas
- Si el modelo genera "Typer", "pyjama" u otros artifacts, se limpian automáticamente
- Para datos sensibles: SIEMPRE usar %localai, nunca %ai
"""

# IPython is optional: ai_helper should import cleanly under pytest/CLI.
try:
    from IPython import get_ipython
    from IPython.display import display, Markdown, Code
except Exception:  # pragma: no cover
    get_ipython = None  # type: ignore[assignment]
    display = Markdown = Code = None  # type: ignore[assignment]


class AINavigator:
    """
    Cliente para Anaconda AI Navigator con interfaz cómoda
    """
    def __init__(self, port: int = 8080, model: Optional[str] = None):
        # Inicializar PRIMERO las variables básicas
        self.conversation_history: List[Dict] = []
        self.model: Optional[str] = None
        self.is_gemma: bool = False
        self.is_deepseek: bool = False
        self.is_llama3: bool = False
        self.is_coder: bool = False
        self.is_chatml: bool = False
        
        self.client = OpenAI(
            base_url=f"http://127.0.0.1:{port}/v1",
            api_key="not-needed"
        )
        
        # Obtener modelo (puede fallar si no hay conexión)
        try:
            self.model = model or self._get_default_model()
        except Exception as e:
            raise ConnectionError(f"No se pudo conectar al servidor en puerto {port}. ¿Está AI Navigator ejecutándose?") from e
        
        model_lower = self.model.lower()
        # Detección de modelos
        self.is_gemma = "gemma" in model_lower
        self.is_deepseek = "deepseek" in model_lower
        self.is_llama3 = "llama-3" in model_lower or "llama3" in model_lower
        self.is_coder = "coder" in model_lower
        
        # Mensaje informativo
        if self.is_deepseek and self.is_coder:
            print("🚀 DeepSeek-Coder detectado - Optimizado para generación de código")
        elif self.is_llama3:
            print("🦙 Llama 3 detectado - Excelente para chat y tareas generales")
        elif self.is_gemma:
            print("💎 Gemma detectado")
        
    def _get_default_model(self) -> str:
        """Obtiene el primer modelo disponible"""
        models = self.client.models.list()
        if not models.data:
            raise ConnectionError("No hay modelos disponibles en el servidor")
        return models.data[0].id
    
    def _build_prompt(self, messages: List[Dict]) -> str:
        """
        Construye el prompt en el formato correcto según el modelo
        """
        if self.is_gemma:
            # Formato Gemma: <start_of_turn>user/assistant<end_of_turn>
            prompt = ""
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                
                if role == "system":
                    # Gemma no tiene system role nativo, lo tratamos como user
                    prompt += f"<start_of_turn>user\n{content}<end_of_turn>\n"
                elif role == "user":
                    prompt += f"<start_of_turn>user\n{content}<end_of_turn>\n"
                elif role == "assistant":
                    prompt += f"<start_of_turn>model\n{content}<end_of_turn>\n"
            
            # Añadir prefijo para que el modelo responda
            prompt += "<start_of_turn>model\n"
            return prompt
            
        elif self.is_chatml:
            # Formato ChatML: <|im_start|>role\ncontent<|im_end|>
            prompt = ""
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                prompt += f"<|im_start|>{role}\n{content}<|im_end|>\n"
            prompt += "<|im_start|>assistant\n"
            return prompt
        
        else:
            # Para otros modelos, usar formato simple
            prompt = ""
            for msg in messages:
                if msg["role"] == "system":
                    prompt += f"System: {msg['content']}\n\n"
                elif msg["role"] == "user":
                    prompt += f"User: {msg['content']}\n\n"
                elif msg["role"] == "assistant":
                    prompt += f"Assistant: {msg['content']}\n\n"
            prompt += "Assistant: "
            return prompt
    
    def _get_stop_tokens(self) -> List[str]:
        """Devuelve los tokens de parada según el modelo"""
        if self.is_gemma:
            return ["<end_of_turn>", "<start_of_turn>"]
        elif self.is_chatml:
            return ["<|im_end|>", "<|im_start|>"]
        else:
            return []
    
    def list_models(self) -> List[str]:
        """Lista todos los modelos disponibles"""
        return [m.id for m in self.client.models.list().data]
    
    def reset_conversation(self):
        """Limpia el historial de conversación"""
        self.conversation_history = []
        print("🗑️  Conversación reiniciada")
    
    def _clean_response(self, text: str) -> str:
        """Limpia artifacts y tokens no deseados"""
        import re
        
        # Lista de artifacts conocidos (añade más si aparecen nuevos)
        artifacts = [
            "<|im_end|>",
            "<|im_start|>",
            "<end_of_turn>",
            "<start_of_turn>",
            "Typer",
            "pyjama",      # Nuevo artifact detectado
            "Pyjama",
            "PYJAMA",
            "User:",
            "Assistant:",
            "System:",
            "Human:",
            "AI:",
        ]
        
        for artifact in artifacts:
            text = text.replace(artifact, "")
        
        # Patrón para detectar palabras sueltas al final (artifacts comunes)
        # Elimina palabras aisladas al final que parecen tokens mal formados
        text = re.sub(r'\s+\b\w{4,8}\b\s*$', '', text)  # Palabra de 4-8 chars al final
        
        # Limpiar espacios múltiples y líneas vacías
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = text.strip()
        
        return text
    
    def _get_stop_tokens(self) -> List[str]:
        """Devuelve los tokens de parada según el modelo"""
        if self.is_gemma:
            return [
                "<end_of_turn>",
                "<start_of_turn>",
                "Typer",
                "User:",
            ]
        elif self.is_chatml:
            return ["<|im_end|>", "<|im_start|>", "Typer"]
        else:
            return ["Typer"]
    
    def chat(self, 
         message: str, 
         system: Optional[str] = None, 
         temperature: float = 0.7,
         max_tokens: int = 2000,
         remember: bool = True) -> str:
        """
        Chat simple o con memoria de conversación.
        Auto-detecta el modelo y aplica el system prompt óptimo.
        """
        # System prompts por defecto según modelo
        if system is None:
            if self.is_deepseek and self.is_coder:
                system = "You are an expert programming assistant. Provide clear, accurate, and efficient solutions."
            elif self.is_llama3:
                system = "You are a helpful, harmless, and honest assistant."
            elif self.is_gemma:
                system = "You are a helpful AI assistant."
            else:
                system = "You are a helpful assistant."
        
        # Construir lista de mensajes
        messages = []
        if remember and self.conversation_history:
            messages.extend(self.conversation_history)
        
        # Para Gemma: combinar system + user en primer mensaje
        if self.is_gemma and not remember:
            combined = f"{system}\n\n{message}"
            messages.append({"role": "user", "content": combined})
        else:
            messages.insert(0, {"role": "system", "content": system})
            messages.append({"role": "user", "content": message})
        
        # Generar respuesta según tipo de modelo
        if self.is_gemma:
            # Usar completions API con formato Gemma
            prompt = self._build_prompt(messages)
            stop_tokens = self._get_stop_tokens()
            
            response = self.client.completions.create(
                model=self.model,
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                stop=stop_tokens
            )
            reply = response.choices[0].text
            
        elif self.is_deepseek or self.is_llama3:
            # Usar chat completions nativo (formato estándar OpenAI)
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            reply = response.choices[0].message.content
            
        else:
            # Fallback: intentar chat completions
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                reply = response.choices[0].message.content
            except:
                # Si falla, usar completions
                prompt = self._build_prompt(messages)
                response = self.client.completions.create(
                    model=self.model,
                    prompt=prompt,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                reply = response.choices[0].text
        
        # Limpiar artifacts
        reply = self._clean_response(reply)
        
        # Guardar en historial
        if remember:
            self.conversation_history.append({"role": "user", "content": message})
            self.conversation_history.append({"role": "assistant", "content": reply})
        
        return reply
    
    def chat_stream(self, 
                    message: str, 
                    system: Optional[str] = None,
                    temperature: float = 0.7,
                    stop_flag: Optional[threading.Event] = None,
                    remember: bool = True) -> Generator[str, None, None]:
        """
        Chat con streaming (respuesta en tiempo real)
        
        Args:
            stop_flag: Evento para detener la generación
            remember: Si True, guarda en el historial de conversación
        """
        # Construir lista de mensajes
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": message})
        
        full_response = ""
        
        # Generar según tipo de modelo
        if self.is_gemma:
            prompt = self._build_prompt(messages)
            stop_tokens = self._get_stop_tokens()
            
            stream = self.client.completions.create(
                model=self.model,
                prompt=prompt,
                temperature=temperature,
                stream=True,
                stop=stop_tokens
            )
            
            for chunk in stream:
                if stop_flag and stop_flag.is_set():
                    break
                
                text = chunk.choices[0].text
                if text:
                    full_response += text
                    yield text
                    
        else:  # Llama 3, DeepSeek, etc.
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=True
            )
            
            for chunk in stream:
                if stop_flag and stop_flag.is_set():
                    break
                
                content = chunk.choices[0].delta.content
                if content:
                    full_response += content
                    yield content
        
        # Guardar en historial si no se canceló y remember=True
        if remember and not (stop_flag and stop_flag.is_set()):
            self.conversation_history.append({"role": "user", "content": message})
            self.conversation_history.append({"role": "assistant", "content": full_response})

    def chat_with_progress(self, message: str, system: Optional[str] = None, remember: bool = True) -> str:
        """
        Igual que chat() pero muestra la respuesta en tiempo real.
        Útil para saber si el modelo está generando o se colgó.
        """
        print("🤖 ", end="", flush=True)
        full_response = []
        
        for chunk in self.chat_stream(message, system=system, remember=remember):
            print(chunk, end="", flush=True)
            full_response.append(chunk)
        
        print("\n")  # Nueva línea al final
        return "".join(full_response)
    
    def code(self, description: str, language: str = "python", explain: bool = False) -> str:
        """
        Especializado para generar código.
        Optimizado para DeepSeek-Coder, Llama 3 y otros modelos.
        """
        # Construir prompt según modelo y modo
        if self.is_deepseek and self.is_coder:
            # DeepSeek-Coder: prompts directos y específicos
            if explain:
                prompt = f"Write {language} code with detailed comments and usage examples for the following task:\n\n{description}"
                system = "You are an expert programmer. Write clean, well-documented code with explanations."
            else:
                prompt = f"Write {language} code:\n\n{description}\n\nCode:"
                system = "You are an expert programmer. Write only code, no explanations."
            
            return self.chat(prompt, system=system, temperature=0.1, remember=False)
        
        elif self.is_llama3:
            # Llama 3: prompts en español o inglés según preferencia
            if explain:
                system = f"""You are an expert {language} programmer. 
                Provide well-documented code with clear explanations and usage examples."""
                prompt = description
            else:
                system = f"""You are an expert {language} programmer. 
                Respond ONLY with code. No explanations, no markdown, just pure code."""
                prompt = f"Task: {description}\n\n{language.capitalize()} code:"
            
            return self.chat(prompt, system=system, temperature=0.2, remember=False)
        
        else:
            # Fallback para otros modelos (Gemma, etc.)
            if explain:
                system = f"""Eres un experto en {language}. Proporciona código bien documentado 
                con comentarios explicativos. Incluye ejemplos de uso."""
            else:
                system = f"""Eres un experto en {language}. Proporciona solo el código solicitado.
                No incluyas explicaciones antes o después del código."""
            
            return self.chat(description, system=system, temperature=0.2, remember=False)   


    def code_with_progress(self, description: str, language: str = "python", explain: bool = False) -> str:
        """
        Igual que code() pero muestra la generación en tiempo real.
        """
        # Construir prompt según modelo (igual que code())
        if self.is_deepseek and self.is_coder:
            if explain:
                prompt = f"Write {language} code with detailed comments and usage examples:\n\n{description}"
                system = "You are an expert programmer. Write clean, well-documented code."
            else:
                prompt = f"Write {language} code:\n\n{description}\n\nCode:"
                system = "You are an expert programmer. Write only code, no explanations."
        
        elif self.is_llama3:
            if explain:
                system = f"You are an expert {language} programmer. Provide well-documented code."
                prompt = description
            else:
                system = f"You are an expert {language} programmer. Respond ONLY with code."
                prompt = f"Task: {description}\n\n{language.capitalize()} code:"
        
        else:
            if explain:
                system = f"Eres un experto en {language}. Proporciona código bien documentado."
            else:
                system = f"Eres un experto en {language}. Proporciona solo el código."
            prompt = description
        
        print(f"💻 ", end="", flush=True)
        full_response = []
        
        # Usar remember=False siempre para código (no contamina el chat)
        for chunk in self.chat_stream(prompt, system=system, remember=False):
            print(chunk, end="", flush=True)
            full_response.append(chunk)
        
        print("\n")
        return "".join(full_response)
        
    
    def explain(self, code: str, detail: str = "medio") -> str:
        """
        Explica código proporcionado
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


# Magic Commands (only register inside a live IPython shell)
def _register_ipython_magics() -> None:
    """Register %local* magics when running inside IPython/Jupyter.

    This function is intentionally safe to import under pytest/CLI:
    if there is no active IPython shell, it becomes a no-op.
    """
    if get_ipython is None:
        return

    ip = get_ipython()
    if ip is None:
        # IPython is installed but no active shell (pytest/CLI).
        return

    from IPython.core.magic import register_line_cell_magic

    @register_line_cell_magic
    def localai(line, cell=None):
        """Tu IA local (Anaconda AI Navigator)."""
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
        """Genera código con tu IA local."""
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
        """Explica código con tu IA local."""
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
        """Streaming con tu IA local."""
        ai = get_ai_instance()
        prompt = cell if cell else line

        print("🤖 [LOCAL] ", end="", flush=True)
        for chunk in ai.chat_stream(prompt):
            print(chunk, end="", flush=True)
        print()

    @register_line_cell_magic
    def localreset(line):
        """Reinicia conversación local."""
        ai = get_ai_instance()
        ai.reset_conversation()

    if os.getenv("LLM_VERBOSE", "0") == "1":
        print("✅ Magic commands LOCALES registrados: %localai, %localcode, %localexplain, %localstream, %localreset")


# Register magics at import time, but safely (no-op under pytest/CLI).
_register_ipython_magics()
    

def switch_model(port=8080):
    """
    Recarga la instancia de AINavigator para detectar un nuevo modelo 
    cargado en Anaconda AI Navigator.
    
    Uso:
        # 1. Cambia el modelo en AI Navigator (GUI)
        # 2. Ejecuta en Jupyter:
        ai = switch_model(8080)
    """
    global _ai_instance
    
    # Limpiar instancia global
    _ai_instance = None
    
    # Limpiar caché de módulos si es necesario
    import sys
    if 'llm.ai_helper' in sys.modules:
        del sys.modules['llm.ai_helper']
    
    # Crear nueva instancia (detectará el modelo actual)
    new_ai = AINavigator(port=port)
    
    print(f"🔄 Modelo cambiado: {new_ai.model}")
    if new_ai.is_deepseek and new_ai.is_coder:
        print("   🚀 Modo: Generación de código (DeepSeek-Coder)")
    elif new_ai.is_llama3:
        print("   🦙 Modo: Chat general (Llama 3)")
    
    return new_ai


#Método de clase alternativo
def reload_instance(port=8080):
    """Alias de switch_model()"""
    return switch_model(port)


# Widget interactivo CON BOTÓN STOP
def chat_widget(ai_instance=None, port=8080, 
                input_height='100px',
                input_width='85%',
                chat_height='500px',
                chat_width='100%'):
    """
    Crea una interfaz de chat interactiva en JupyterLab con botón STOP
    """
    try:
        import ipywidgets as widgets
        from IPython.display import display
    except ImportError as e:
        raise ImportError("Se requiere ipywidgets. Instala con: pip install ipywidgets") from e
    
    ai = ai_instance or get_ai_instance(port)
    
    # Flag para controlar la cancelación
    stop_flag = threading.Event()
    generation_thread = None
    
    # Área de mensajes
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
    
    input_box = widgets.Textarea(
        placeholder='Escribe tu mensaje aquí...\n(Shift+Enter para nueva línea)',
        layout=widgets.Layout(width='75%', height=input_height)
    )
    
    send_btn = widgets.Button(
        description='Enviar',
        button_style='primary',
        icon='paper-plane',
        layout=widgets.Layout(width='10%', height=input_height)
    )
    
    stop_btn = widgets.Button(
        description='Stop',
        button_style='danger',
        icon='stop',
        disabled=True,
        tooltip='Detener generación',
        layout=widgets.Layout(width='10%', height=input_height)
    )
    
    clear_btn = widgets.Button(
        description='Limpiar',
        button_style='warning',
        icon='trash',
        layout=widgets.Layout(width='10%', height='35px')
    )
    
    status_label = widgets.Label(value="✅ Listo")
    
    def generate_in_thread(msg):
        """Función que corre en thread separado"""
        nonlocal generation_thread
        
        try:
            # Acumular respuesta
            chunks = []
            
            for chunk in ai.chat_stream(msg, stop_flag=stop_flag, remember=True):
                if stop_flag.is_set():
                    break
                chunks.append(chunk)
            
            # Construir texto final
            response_text = "".join(chunks)
            
            if stop_flag.is_set():
                response_text += "\n\n⛔ **[Generación detenida]**"
            else:
                response_text += "\n\n---"
            
            # Limpiar "Generando..." y mostrar resultado usando append_stdout (thread-safe)
            # Nota: No podemos limpiar fácilmente, así que mostramos debajo
            output.append_stdout(response_text + "\n")
                
        except Exception as e:
            output.append_stdout(f"\n\n❌ Error: {e}\n")
        finally:
            # Resetear UI
            stop_flag.clear()
            send_btn.disabled = False
            stop_btn.disabled = True
            status_label.value = "✅ Listo"
            generation_thread = None
    
    def on_send(_):
        nonlocal generation_thread
        
        msg = input_box.value.strip()
        if not msg:
            return
        
        # Mostrar mensaje inmediatamente
        output.append_stdout(f"🧑 Tú: {msg}\n")
        output.append_stdout("🤖 IA: ⏳ Generando...\n")
        
        stop_flag.clear()
        input_box.value = ""
        send_btn.disabled = True
        stop_btn.disabled = False
        status_label.value = "🤖 Generando... (pulsa STOP para cancelar)"
        
        generation_thread = threading.Thread(target=generate_in_thread, args=(msg,))
        generation_thread.start()
    
    def on_stop(_):
        if generation_thread and generation_thread.is_alive():
            stop_flag.set()
            status_label.value = "⛔ Deteniendo..."
    
    def on_clear(_):
        if generation_thread and generation_thread.is_alive():
            stop_flag.set()
            generation_thread.join(timeout=1)
        
        output.clear_output()
        ai.reset_conversation()
        output.append_stdout("🗑️ Conversación reiniciada\n\n")
        
        stop_flag.clear()
        send_btn.disabled = False
        stop_btn.disabled = True
        status_label.value = "✅ Listo"
    
    send_btn.on_click(on_send)
    stop_btn.on_click(on_stop)
    clear_btn.on_click(on_clear)
    
    controls = widgets.HBox([input_box, send_btn, stop_btn])
    toolbar = widgets.HBox([clear_btn, status_label], layout=widgets.Layout(justify_content='space-between'))
    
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
        from IPython.display import display
    except ImportError as e:
        raise ImportError("Se requiere ipywidgets") from e
    
    ai = ai_instance or get_ai_instance(port)
    
    stop_flag = threading.Event()
    generation_thread = None
    
    chat_height_slider = widgets.IntSlider(
        value=400, min=200, max=1000, step=50,
        description='Chat:', continuous_update=False
    )
    
    input_height_slider = widgets.IntSlider(
        value=80, min=40, max=300, step=10,
        description='Input:', continuous_update=False
    )
    
    apply_btn = widgets.Button(description='Aplicar', button_style='success')
    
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
            layout=widgets.Layout(width='70%', height=f'{input_h}px')
        )
        
        send_btn = widgets.Button(
            description='Enviar', 
            button_style='primary',
            layout=widgets.Layout(width='12%', height=f'{input_h}px')
        )
        
        stop_btn = widgets.Button(
            description='Stop',
            button_style='danger',
            icon='stop',
            disabled=True,
            layout=widgets.Layout(width='12%', height=f'{input_h}px')
        )
        
        clear_btn = widgets.Button(description='Limpiar', button_style='warning')
        
        def on_send(_):
            nonlocal generation_thread
            
            msg = input_box.value.strip()
            if not msg: 
                return
            
            # Mostrar mensaje inmediatamente
            output.append_stdout(f"🧑 Tú: {msg}\n")
            output.append_stdout("🤖 IA: ⏳ Generando...\n")
            
            stop_flag.clear()
            input_box.value = ""
            send_btn.disabled = True
            stop_btn.disabled = False
            
            def generate():
                try:
                    chunks = []
                    
                    for chunk in ai.chat_stream(msg, stop_flag=stop_flag, remember=True):
                        if stop_flag.is_set():
                            break
                        chunks.append(chunk)
                    
                    response_text = "".join(chunks)
                    
                    if stop_flag.is_set():
                        response_text += "\n\n⛔ **[Generación detenida]**"
                    else:
                        response_text += "\n\n---"
                    
                    output.append_stdout(response_text + "\n")
                        
                except Exception as e:
                    output.append_stdout(f"\n\n❌ Error: {e}\n")
                finally:
                    stop_flag.clear()
                    send_btn.disabled = False
                    stop_btn.disabled = True
            
            generation_thread = threading.Thread(target=generate)
            generation_thread.start()
        
        def on_stop(_):
            stop_flag.set()
        
        def on_clear(_):
            if generation_thread and generation_thread.is_alive():
                stop_flag.set()
            output.clear_output()
        
        send_btn.on_click(on_send)
        stop_btn.on_click(on_stop)
        clear_btn.on_click(on_clear)
        
        return widgets.VBox([
            widgets.HBox([clear_btn]),
            output,
            widgets.HBox([input_box, send_btn, stop_btn])
        ])
    
    def on_apply(_):
        new_interface = build_interface(
            chat_height_slider.value, 
            input_height_slider.value
        )
        main_container.children = [new_interface]
    
    apply_btn.on_click(on_apply)
    on_apply(None)
    
    controls = widgets.HBox([
        chat_height_slider, 
        input_height_slider, 
        apply_btn
    ])
    
    display(widgets.VBox([controls, main_container]))