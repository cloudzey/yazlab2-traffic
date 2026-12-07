import os

try:
    from dotenv import load_dotenv
    load_dotenv()  
except ImportError:  
    pass


def get(name, default=None, cast=str):
    val = os.environ.get(name)
    if val is None or val == "":
        if default is None:
            raise KeyError(f"Ayar eksik: {name} (.env dosyasını kontrol et)")
        val = str(default)
    if cast is bool:
        return val.strip().lower() in ("1", "true", "yes", "evet")
    return cast(val)