# Version hardcoded since we're using local source, not PyPI package
__version__ = "0.1.4"


from .tts import ChatterboxTTS
from .vc import ChatterboxVC
from .mtl_tts import ChatterboxMultilingualTTS, SUPPORTED_LANGUAGES