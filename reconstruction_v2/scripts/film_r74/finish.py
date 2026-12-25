"""Finish the native 24 fps frames. FFmpeg is used for grading, glow and playback encoding."""
from pathlib import Path
import subprocess,sys,json,hashlib
root=Path(__file__).resolve().parents[2]
work=root/'renders'/'film_r74'
img=work/'negatives'
titles=work/'titles_final'
deliver=work/'delivery'
deliver.mkdir(exist_ok=True)
def ff(*args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-filter_complex_threads','3',*map(str,args)],check=True,cwd=work)
def graph(mode):
    # Very soft optical scattering on specular lights. Work in RGB before YUV subsampling.
    v=("[0:v]format=gbrp,split=2[key][glint];"
       "[glint]lutrgb=r='max(val-178,0)*0.73':g='max(val-178,0)*0.81':b='max(val-178,0)*0.96',"
       "scale=480:270:flags=area,gblur=sigma=10:steps=3,scale=1920:1080:flags=bicubic,format=gbrp[glow];"
       "[key][glow]blend=all_mode=screen:all_opacity=0.67,format=rgb24,"
       "vignette=angle=0.48:eval=init:dither=1,"
       "curves=master='0/0 0.065/0.056 0.30/0.304 0.74/0.787 1/1',format=rgb24[beauty];")
    if mode=='film':
        v+=("[1:v]format=rgba,settb=1/24,setpts=PTS+518[type];"
            "[beauty][type]overlay=x=1152:y=360:format=rgb:eof_action=repeat:enable='gte(n,518)'[frame];")
    elif mode=='cover':
        v+="[beauty][1:v]overlay=x=1152:y=360:format=rgb[frame];"
    else:v+="[beauty]null[frame];"
    v+=("[frame]scale=out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv444p,"
        "eq=saturation=1.115:contrast=1.015:brightness=0.004")
    if mode=='film':
        v+=",fade=t=out:s=563:n=12,format=yuv420p[out]"
    else:
        v+=",scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24[out]"
    return v
def still(frame,expo):
    cover=frame>=544
    source=['-i',img/f'{frame:04d}.png']
    if cover: source+=['-i',titles/'0544.png']
    ff(*source,'-filter_complex',graph('cover' if cover else 'photo'),'-map','[out]','-map_metadata','-1',
       '-frames:v','1','-threads','2','-compression_level','6',expo)
def show():
    for f in (22,99,173,213,241,288,576):
        still(f,work/f'grade_{f}.png')
def film():
    assert all((img/f'{f:04d}.png').stat().st_size>50000 for f in range(1,577))
    assert all((titles/f'{f:04d}.png').stat().st_size>5000 for f in range(519,545))
    out=deliver/'GSX250R.mp4'
    ff('-framerate','24','-start_number','1','-i',img/'%04d.png','-framerate','24','-start_number','519','-i',titles/'%04d.png',
       '-filter_complex',graph('film'),'-map','[out]','-map_metadata','-1','-metadata','title=SUZUKI  /  GSX250R',
       '-an','-c:v','libx264','-threads','8','-crf','15','-preset','medium','-pix_fmt','yuv420p','-profile:v','high','-level:v','4.1',
       '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
       '-g','48','-force_key_frames','2,6,8,10,12,20','-movflags','+faststart','-frames:v','576',out)
    still(564,deliver/'GSX250R_Cover.png')
    print(out,out.stat().st_size,flush=True)
    result=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(out)],encoding='utf8'))
    st=result['streams'][0]
    assert (st['width'],st['height'],st['avg_frame_rate'],st['nb_read_frames'],st['duration'],st['codec_name'])==(1920,1080,'24/1','576','24.000000','h264')
    assert (st['pix_fmt'],st['color_space'])==('yuv420p','bt709')
    result['sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
    (work/'master.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('Final master verified',flush=True)
if __name__=='__main__':
    if 'test' in sys.argv:show()
    else:film()
