g(){ v/bin/edge-tts --voice ar-SA-HamedNeural --rate=$3 --text "$2" --write-media $1.mp3 2>&1 | tail -1
ffmpeg -y -v error -i $1.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse" -ar 48000 $1.wav; echo $1 $(ffprobe -v error -show_entries format=duration -of csv=p=0 $1.wav); }
g a1 "عندك صراصير تدخل من تحت الباب؟" +12% &
g a2 "هذا هو الحل! ركّبها بدون لصق ولا مسامير." +15% &
g a3 "سكّر الباب، وتسكّرت الفتحة. اطلبها الحين!" +22% &
g b1 "تبي الحل؟ ثانيتين وتركب، بدون لصق!" +20% &
g b2 "فوم من جوّا وجلد صناعي من برّا." +18% &
g b3 "وتتحرك مع الباب. اطلبها الحين!" +18% &
wait
