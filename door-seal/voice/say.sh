# bash say.sh : every voice line -> l/NAME.wav (48 kHz, silence trimmed at both ends)
g(){ v/bin/edge-tts --voice ar-SA-HamedNeural --rate=$2 --text "$3" --write-media l/$1.mp3 2>&1 | tail -1
ffmpeg -y -v error -i l/$1.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse" -ar 48000 -ac 1 l/$1.wav; echo $1 $(ffprobe -v error -show_entries format=duration -of csv=p=0 l/$1.wav); }
g p1 +8% "عندك نمل وصراصير تدخل عليك من تحت الباب؟" &
g p2 +5% "المشكلة مو في نظافة بيتك، المشكلة في هالفتحة!" &
g p3 +5% "والحل بسيط. ركّب هذي تحت الباب، بدون لصق وبدون مسامير." &
g p4 +8% "الحين سكّر الباب، وشوف. الفتحة تسكّرت، والضوء راح." &
g p5 +5% "من جوّا فوم، ومن برّا جلد صناعي." &
g p6 +5% "وتتحرك مع الباب وهي ثابتة مكانها. اطلبها الحين!" &
wait
g q1 +8% "تعرف وش هذي؟ هذي سدّادة للباب، تسكّر الفتحة اللي تحته." &
g q2 +5% "نفس الفتحة اللي يدخل منها الغبار، والنمل، والصراصير." &
g q3 +5% "تدخّلها من تحت الباب وبس. لا لصق، ولا مسامير، ولا تحتاج فنّي." &
g q4 +5% "طرف داخل الغرفة، وطرف برّا، والباب بينهم." &
g q5 +5% "تفتح وتسكّر عادي، وهي مكانها. اطلبها الحين لبيتك!" &
wait
