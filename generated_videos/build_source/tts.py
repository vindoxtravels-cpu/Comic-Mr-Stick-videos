import ctypes, numpy as np, espeakng_loader as L
lib = ctypes.CDLL(L.get_library_path())
class EV(ctypes.Structure):
    _fields_=[("type",ctypes.c_int),("uid",ctypes.c_uint),("text_position",ctypes.c_int),("length",ctypes.c_int),
              ("audio_position",ctypes.c_int),("sample",ctypes.c_int),("user_data",ctypes.c_void_p),("id",ctypes.c_char*8)]
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.POINTER(EV))
lib.espeak_Initialize.restype=ctypes.c_int
SR = lib.espeak_Initialize(1, 300, L.get_data_path().encode(), 0)
_pcm=[]; _words=[]
def _cb(wav,n,ev):
    if wav and n>0: _pcm.append(np.ctypeslib.as_array(wav,(n,)).copy())
    i=0
    while ev[i].type!=0:
        if ev[i].type==1: _words.append((ev[i].audio_position/1000.0, ev[i].text_position, ev[i].length))
        i+=1
    return 0
_cbo = CB(_cb); lib.espeak_SetSynthCallback(_cbo)
def speak(text, voice="en-us", rate=165, pitch=50, rng=50):
    _pcm.clear(); _words.clear()
    lib.espeak_SetVoiceByName(voice.encode())
    lib.espeak_SetParameter(1, rate, 0); lib.espeak_SetParameter(3, pitch, 0); lib.espeak_SetParameter(4, rng, 0)
    b=text.encode()
    lib.espeak_Synth(b, len(b)+1, 0, 1, 0, 0, None, None)
    lib.espeak_Synchronize()
    a = np.concatenate(_pcm).astype(np.float32)/32768.0 if _pcm else np.zeros(1,np.float32)
    words=[]
    for t,pos,ln in _words:
        words.append((t, b[pos-1:pos-1+ln].decode(errors="ignore") if pos>0 else ""))
    return a, list(words)
if __name__=="__main__":
    a,w=speak("Thirty years of reading the checklist.", "en-us+m3", 150, 30)
    print(SR, len(a)/SR, w)
