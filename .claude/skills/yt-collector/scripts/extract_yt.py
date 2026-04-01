import sys
import subprocess
import json
import os

def extract_transcript(url):
    """
    Extracts subtitles/transcript from a YouTube URL using yt-dlp.
    """
    try:
        # Command to get subtitles in json format
        # --skip-download: Don't download the video
        # --write-auto-subs: Write automatically generated subtitles
        # --sub-lang ko: Korean subtitles
        # --get-subs: Print subtitles to stdout (some versions might not support this directly to stdout well)
        
        # Simpler approach: Download subtitles to a temporary file and read it
        output_tmpl = "/tmp/yt_transcript.%(ext)s"
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-subs",
            "--sub-lang", "ko",
            "--convert-subs", "srt",
            "-o", output_tmpl,
            url
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        # Check for the srt file (yt-dlp naming might vary, usually /tmp/yt_transcript.ko.srt)
        srt_path = "/tmp/yt_transcript.ko.srt"
        if os.path.exists(srt_path):
            with open(srt_path, "r", encoding="utf-8") as f:
                content = f.read()
            os.remove(srt_path)
            return content
        else:
            return "Transcript not found. Check if the video has subtitles."
            
    except Exception as e:
        return f"Error extracting transcript: {str(e)}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_yt.py <youtube_url>")
        sys.exit(1)
    
    video_url = sys.argv[1]
    transcript = extract_transcript(video_url)
    print(transcript)
