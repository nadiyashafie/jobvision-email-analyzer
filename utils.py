import arabic_reshaper
from bidi.algorithm import get_display

def format_persian(text):
    reshaped_text = arabic_reshaper.reshape(str(text))
    return get_display(reshaped_text)