import asyncio, subprocess, edge_tts
L={'a':'Aku nampak kapal tu.','b':'Sekejap je. Lepas tu, hilang.'}
async def go():
    for k,s in L.items():
        c=edge_tts.Communicate(s,'ms-MY-OsmanNeural',rate='-12%',pitch='-22Hz')
        await c.save(f'build/{k}.mp3')
asyncio.run(go())
for k in L:
    subprocess.run(['ffmpeg','-y','-v','error','-i',f'build/{k}.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ar','48000','-ac','1',f'build/{k}.wav'],check=True)
