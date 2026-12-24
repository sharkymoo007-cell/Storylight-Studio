"""Render a self-contained sample in the configured library."""
import time
import engine_v2 as engine

STORY = "Nova the blue robot walked through the meadow. Nova found a star. Nova waved in the village at night."

def demo():
    start=engine.dispatch('create_project',dict(title="Nova and the Star",story=STORY,mode='autonomous'))
    k=start['project']
    print('Demo project',k,flush=True)
    def call(tool,**kwargs):
        return engine.dispatch(tool,dict(project=k,**kwargs))
    call('time_silent',seconds=2,quality='Draft')
    job=call('queue_render',options=dict(mode='build'))
    deadline=time.monotonic()+900
    while time.monotonic()<deadline:
        row=next(x for x in call('get_progress')['jobs'] if x['id']==job['id'])
        if row['state']=='complete':break
        if row['state']!='running' and row['state']!='queued':raise RuntimeError(row['detail'])
        time.sleep(2)
    else:raise TimeoutError('Check Renders for progress')
    call('select_version',id=job['id'])
    result=call('review_project')
    if not result['passed']:raise RuntimeError(result)
    print(result)
    print(engine.VERSIONS/str(job['id'])/'film.mp4')
    return k

if __name__=='__main__':demo()
