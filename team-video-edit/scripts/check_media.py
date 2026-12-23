#!/usr/bin/env python3
"""Read-only checks for a local video file."""
import argparse
import json
import subprocess
from pathlib import Path


def run(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def local(path):
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(p)
    return str(p)


def digest(path, stream):
    return run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', path,
               '-map', stream, '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('--same-video')
    parser.add_argument('--same-audio')
    args = parser.parse_args()
    path = local(args.video)
    info = json.loads(run('ffprobe', '-v', 'error', '-of', 'json', '-show_entries',
        'format=duration:stream=index,codec_type,codec_name,width,height,display_aspect_ratio,avg_frame_rate,start_time,duration,nb_frames,sample_rate,channel_layout:stream_disposition=attached_pic', path))
    if not any(s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')
               for s in info.get('streams', [])):
        raise SystemExit('没有检测到视频流')
    run('ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-abort_on', 'empty_output_stream',
        '-i', path, '-map', '0:V', '-map', '0:a?', '-f', 'null', '-')
    info['decode'] = 'ok'
    for stream, ref in [('0:V:0', args.same_video), ('0:a:0', args.same_audio)]:
        if ref:
            value = digest(path, stream)
            if value != digest(local(ref), stream):
                raise SystemExit('流数据与基准不同 ' + stream)
            info[stream] = value
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        raise SystemExit(str(error))
