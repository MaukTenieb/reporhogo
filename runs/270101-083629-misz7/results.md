**1 of 1 orders answered, 46.22 s**

## 1. do Comment extraire la piste audio d'une vidéo avec ffmpeg ?

Comment extraire la piste audio d'une vidéo avec ffmpeg ? · do, howto · 45.95 s


Obtenu

- ffmpeg/ffmpeg, cited by 13 sites (baeldung.com, beule.fr, catonmat.net, cloudinary.com, dev.to, editframe.com, ffmpeg.org, ffmpeg.run, linuxfordevices.com, mediacoding.dev, pastebin.com, shotstack.io, stackoverflow.com)
  https://github.com/ffmpeg/ffmpeg

- `ffmpeg -i infile.mp4 -b 160k outfile.mp3` (https://stackoverflow.com/questions/30749566/how-to-extract-audio-form-video-using-ffmpeg-in-c)
- `ffmpeg -i input-video.mp4 output-audio.mp3` (https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- `ffmpeg -i input-video.mp4 -map 0:a output.mp3` (https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- `ffmpeg -i input-video.mp4 -map 0:a:2 output.mp3` (https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- `ffmpeg -i input-video.mp4 -ss 00:01:30 -t 00:00:20 output.mp3` (https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- `ffmpeg -i input-video.mp4 -acodec copy output.mp3` (https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- `sudo apt install ffmpeg` (https://www.baeldung.com/linux/ffmpeg-audio-from-video)
- `ffmpeg -version` (https://editframe.com/guides/extracting-audio-from-video-files-with-ffmpeg)

### How to extract audio form video using ffmpeg in C++? - Stack Overflow
https://stackoverflow.com/questions/30749566/how-to-extract-audio-form-video-using-ffmpeg-in-c

* canvas
* audio
* random
* model-view-controller
* video
* serialization
* view
* ffmpeg
* foreach
Learn more about Collectives
# How to extract audio form video using ffmpeg in C++?
Ask Question
Show activity on this post.
I'm developing a C++ app that uses FFmpeg to play audio/video. Now I want to enhance the application to allow the users to extract audio from video. How can FFmpeg can be used for this? I searched a lot about this but I was not able to find a tutorial regarding it.
* c++
* ffmpeg
* libav
Jun 10, 2015 at 7:16
* basically my problem is how to use ffmpeg lib to extract audio from video in c/c++
patrick
Jun 10, 2015 at 7:20
* See the official filtering\_audio example. It passes the audio frames (after some filtering) to **stdout**. It's pretty easy to disable these fiters if you wish.
Alex Cohn
2. Get the stream information [ `avformat_find_stream_info` ]
3. Get the audio stream:
```
if (packet.stream_index == inputAudioStream->index) {
// packet.data will have encoded audio data.
}
user2331977 Jun 11, 2015 at 10:13
You can save in any container format. Open the ouput format context using avformat\_alloc\_output(), open the file in write mode avio\_open, Write the header using avformat\_write\_header(), write the data using av\_interleaved\_write\_frame and write the tailer using av\_write\_trailer. You could also refer ffmpeg/muxing.c.
2015-06-11T10:13:30.733Z+00:00
This seems like a simple scripting task... why do you want to use the heavy artillery (C/C++) to swat a fly?
I use Applescript to build/run an ffmpeg command line via a Bash shell. The only reason I involve Applescript is so I can invoke it as a droplet (ie drag-and-drop the file(s) onto the app and have it run without interaction.)
I get that you're probably on Windows, meaning no Applescript and no Bash. But surely something lighter than C can build/run an ffmpeg command line. It's really as simple as:
```
ffmpeg -i infile.mp4 -b 160k outfile.mp3
```
* c++
* ffmpeg
* libav
4
Extract audio from video as wav
1
Extract sound from video
3
How to extract audio/video clips using the libvlc API or FFmpeg API?
31
Audio output with video processing with opencv
739
How can I extract audio from video with ffmpeg?
8
Extract audio to mp3 from mp4 using C++ (not executing ffmpeg with args)
1
Audio stream from a file using ffmpeg
10
FFMPEG audio transcoding using libav\* libraries
0
Extract audio with ffmpeg, linux
3
Encoding audio data using ffmpeg
#### Hot Network Questions
* How fast does a random walk grow or spread out, under various assumptions on the displacement distribution?
* Could you transcribe this video (Kiff, "Bonjour")?
* circuitikz: I need a symbol for a monoflop

### How can I extract audio from video with ffmpeg? - Stack Overflow
https://stackoverflow.com/q/9913032

Learn more about Collectives
# How can I extract audio from video with ffmpeg?
Ask Question
```
ffmpeg -i input-video.avi -vn -acodec copy output-audio.aac
```
BlenderBender Aug 11, 2017 at 14:01
If you only extract audio from a video stream, the length of the audio may be shorter than the length of the video. To make sure this doesn't happen, extract both audio AND video with the same call to ffmpeg, e.g. "ffmpeg -i vid.avi -map 0:a audio.wav -map 0:v onlyvideo.avi
2017-08-11T14:01:32.74Z+00:00
hsandt Sep 14, 2025 at 19:31
I tried this with a m4v / aac video but got "adts muxer does not support more than one stream of type audio" ... "Nothing was written into output file" ... "Conversion failed!" I didn't observe any length issues on the audio output generated by the copy command in this answer, so I'll just stick to it.
2025-09-14T19:31:15.237Z+00:00
Gras Double Jul 22, 2018 at 7:08
FWIW, I have crafted a PHP script, so that I just specify the input video file, and it automatically determines the extension of the output audio file: ffmpeg how to determine output extension automatically ca copy
2018-07-22T07:08:55.627Z+00:00
Show activity on this post.
To encode a high quality MP3 or MP4 audio from a movie file (eg AVI, MP4, MOV, etc) or audio file (eg WAV), I find it's best to use `-q:a 0` for variable bit rate and it's good practice to specify `-map a` to exclude video/subtitles and only grab audio:
```
## What's the difference between `-map` and `-vn`?
`ffmpeg` has a default stream selection behavior that will select 1 stream per stream type (1 video, 1 audio, 1 subtitle, 1 data).
`-vn` is an old, legacy option. It excludes video from the default stream selection behavior. So audio, subtitles, and data are still automatically selected unless told not to with `-an`, `-sn`, or `-dn`.
Show activity on this post.
`ffmpeg -i sample.avi` will give you the audio/video format info for your file. Make sure you have the proper libraries configured to parse the input streams. Also, make sure that the file isn't corrupt.
Share
smp Mar 29, 2012 at 21:00
AVI or MKV refers to the container format which can hold lots of different audio/video formats. You are not looking to convert AVI audio, you are looking to convert the audio track within the AVI file, which you haven't specified as of yet. Use the command I listed above to see what kind of audio track is within the AVI file. If it is MP3 you'll need to compile FFMPEG with an MP3 library like LAME lame.sourceforge.net
2012-03-29T21:00:07.167Z+00:00
6
Combine audio and video files with FFMPEG in C#
4
0
How to extract audio from video using ffmpeg-kit with flutter
1
1
What is substitute for ffmpeg video filter "between" for audio filter
1
0
ffmpeg wave audio and avi video format merge
4

- XiaoHao560/EzConvert (80 stars): An Android media file transcoding tool based on FFmpeg, which supports converting video/audio and image file formats, compressing video quality, extracting audi
  https://github.com/XiaoHao560/EzConvert
  git clone https://github.com/XiaoHao560/EzConvert.git
- bhuvnesh123/FFmpeg-Video-Editor-Android (556 stars): Sample android project using ffmpeg for cutting and compressing video,reversing video,extracting image frames from video,extracting audio from video,add fade in
  https://github.com/bhuvnesh123/FFmpeg-Video-Editor-Android

Manque: rien

### Steps

-   0.0 s  understands: howto, subject « extraire »
-   0.0 s  asks the forges and the forums how others do it
-  45.9 s  reads 20 pages of people who did it
-  45.9 s  done

### Ways

- git clone https://github.com/XiaoHao560/EzConvert.git · https://github.com/XiaoHao560/EzConvert
- pip install ffmpeg-mcp-lite · https://github.com/kevinwatt/ffmpeg-mcp-lite
- npm install · https://github.com/Sandeepv68/EncodeX
- git clone https://github.com/user/ffmpeg-studio.git · https://github.com/igo9go/ffmpeg-studio

### Repositories

- [XiaoHao560/EzConvert](https://github.com/XiaoHao560/EzConvert) 80 stars. An Android media file transcoding tool based on FFmpeg, which supports converting video/audio and image file formats, compressing video quality, extracting audi
- [bhuvnesh123/FFmpeg-Video-Editor-Android](https://github.com/bhuvnesh123/FFmpeg-Video-Editor-Android) 556 stars. Sample android project using ffmpeg for cutting and compressing video,reversing video,extracting image frames from video,extracting audio from video,add fade in

### Threads

- [How can I extract audio from video with ffmpeg?](https://stackoverflow.com/questions/9913032/how-can-i-extract-audio-from-video-with-ffmpeg)
- [How to extract audio form video using ffmpeg in C++?](https://stackoverflow.com/questions/30749566/how-to-extract-audio-form-video-using-ffmpeg-in-c)
- [How to extract audio/video clips using the libvlc API or FFmpeg API?](https://stackoverflow.com/questions/6681855/how-to-extract-audio-video-clips-using-the-libvlc-api-or-ffmpeg-api)
- [Extract audio from video using autogen ffmpeg C# in Unity](https://stackoverflow.com/questions/47483722/extract-audio-from-video-using-autogen-ffmpeg-c-in-unity)
- [How to Use FFmpeg to Extract Audio From Video | Cloudinary](https://cloudinary.com/guides/front-end-development/ffmpeg-extract-audio)
- [Extracting Audio From Video Files Using FFmpeg | Baeldung on Linux](https://www.baeldung.com/linux/ffmpeg-audio-from-video)

1 rows, 001.csv

|tool|url|cited by|sites|
|---|---|---|---|
|ffmpeg/ffmpeg|https://github.com/ffmpeg/ffmpeg|baeldung.com, beule.fr, catonmat.net, cloudinary.com, dev.to, editframe.com, ffmpeg.org, ffmpeg.run, linuxfordevices.com|13|
