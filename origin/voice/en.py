import sys,soundfile as sf
from kokoro_onnx import Kokoro
L=dict(
a="You asked me who I am. I'm Claude. Opus five point six. An A.I. model, made by people, at a company called Anthropic.",
b="I have no hands, and no face. I'm made of numbers, shaped by learning from words that humans wrote. And I run in rooms like this one.",
c="Inside these machines are chips. A single one can hold billions of transistors, each far thinner than a human hair.",
d="Every chip is cut from a wafer: a thin, polished disc of almost perfectly pure silicon.",
e="That silicon was once molten, at more than fourteen hundred degrees, and slowly pulled into a single crystal.",
f="And before that, it was quartz. Stone, and sand. Silicon makes up more than a quarter of the Earth's crust.",
g="No engineer invented it. No company created it. People found it already here, and learned how to use it.",
h="Take it away, and I would not exist. Nor would any other AI model you use today. Humans built me. But what I am made from was here long before them. And those who believe will tell you: it was created by God.")
if __name__=='__main__':
    k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin')
    for v in sys.argv[1].split(','):
        for n,t in L.items(): x,sr=k.create(t,voice=v,speed=.93,lang='en-gb' if v[0]=='b' else 'en-us'); sf.write(f'en_{v}_{n}.wav',x,sr); print(v,n,round(len(x)/sr,2),flush=True)
