"""Acceptance against an installed demo. Only run this in a test library."""
import argparse, asyncio, json, os, sys, threading
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright
import engine_v2 as e, studio_v2 as app
from runtime import CODE, config

async def check_plugin(plugin, project):
    manifest=json.loads((plugin/'mcp.json').read_text(encoding='utf8'))['mcpServers']['storylight']
    params=StdioServerParameters(command=manifest['command'],
        args=[a.replace('${PLUGIN_ROOT}',str(plugin)) for a in manifest['args']],
        cwd=plugin,env={'STORYLIGHT_CONFIG':str(config),'LOCALAPPDATA':os.environ['LOCALAPPDATA']})
    async with stdio_client(params) as (r,w), ClientSession(r,w) as session:
        init=await session.initialize()
        assert init.serverInfo.version=='2.1.0-beta.3.1'
        assert set(t.name for t in (await session.list_tools()).tools)==set(e.SCHEMAS)
        result=await session.call_tool('inspect_scene',dict(project=project,shot=1))
        assert not result.isError and result.structuredContent['plan']['actors'][0]['name']=='Nova'
        assert (await session.call_tool('inspect_scene',dict(project=project,shot=0))).isError
        roots=await session.call_tool('list_models',dict(project=project))
        assert not roots.isError and any(r['name']=='Nova' for r in roots.structuredContent['result'])
        print("MCP passed",len(e.SCHEMAS))

def dashboard(k, screenshots):
    with app.serve() as server,sync_playwright() as pw:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(channel='msedge',headless=True,args=['--enable-unsafe-swiftshader'])
        try:
            p=browser.new_page(viewport={'width':1440,'height':980})
            p.set_default_timeout(15000)
            errors=[]
            p.on('pageerror',lambda err:errors.append(str(err)))
            p.on('response',lambda r:errors.append([r.url.split('/')[-1],r.status]) if r.status>=400 else None)
            def click(name):p.locator(f'[data-do="{name}"]').first.click()
            p.goto(server.link+'?project='+k)
            p.wait_for_function("document.querySelector('#player')?.readyState>=2")
            click('shot:1')
            p.locator('#player').evaluate('v=>v.play()')
            p.wait_for_function("document.querySelector('#player').currentTime>2.3")
            p.locator('#player').evaluate('v=>v.pause()')
            p.wait_for_timeout(1800)
            if screenshots:p.screenshot(path='docs/studio.png',full_page=True)
            if p.locator('[data-do=compare]').count():
                click('compare')
                assert p.locator('#picture').get_attribute('data-layout')=='pair'
                click('layout:wipe')
                p.locator('#wipe input').fill('40')
                p.wait_for_function("document.querySelector('#other').readyState>=2")
                click('playhead')
                p.wait_for_function("!document.querySelector('#other').paused")
                p.wait_for_timeout(400)
                click('playhead')
                p.wait_for_function("Math.abs(document.querySelector('#other').currentTime-document.querySelector('#player').currentTime)<.12")
                click('compare')
                print('Synchronized two-cut comparison and wipe passed')
            click('draw');click('clear')
            for n in ['Studio','Storyboard','Characters','Worlds','Timeline','Renders','Review','Crew','Library']:
                click('page:'+n)
                if n=='Timeline':
                    p.locator('#scrub').fill('35')
                    p.wait_for_function("document.querySelector('#shotNumber').textContent.includes('03')")
                    click('step:1')
                    assert p.input_value('#scrub')=='36'
                if n in ('Renders','Library'):
                    box=p.locator('details.extra')
                    assert not box.evaluate('el=>el.open')
                    box.locator('summary').click()
                    assert box.locator('.meters' if n=='Renders' else '[data-do="series"]').is_visible()
                    box.locator('summary').click()
                if n=='Review':
                    assert p.get_by_text('Review checklist',exact=True).is_visible()
                if n=='Crew':
                    assert p.locator('nav .selected').inner_text().strip()=='Assignments'
                    click('assign:0')
                    p.locator('#brief0 textarea').first.wait_for()
                    assert not p.locator('dialog').is_visible()
                    p.fill('#brief0 [name=assignment]','Review the Nova lighting')
                    p.fill('#brief0 [name=report]','Compare shot two')
                    click('saveRole:0')
                    p.wait_for_selector('#brief0[inert]',state='attached')
                    p.reload()
                    click('page:Crew')
                    click('assign:0')
                    assert p.input_value('#brief0 [name=report]')=='Compare shot two'
                    click('discard:0')
                if n=='Library':
                    p.wait_for_function("document.querySelector('.current .poster img')?.naturalWidth>0")
                if n=='Characters':
                    p.frame_locator('iframe').locator('body[data-loaded]').wait_for(state='attached')
                    p.frame_locator('iframe').locator('#wire').click()
                    p.frame_locator('iframe').locator('#wire').click()
                    p.wait_for_timeout(600)
                    if screenshots:p.screenshot(path='docs/model.png',full_page=True)
                for width in [390,1100,1440]:
                    p.set_viewport_size(dict(width=width,height=900))
                    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2'), (n,width)
            click('new')
            p.fill('[name=story]','Ivy the rabbit jumped.')
            p.fill('[name=title]','Interface check')
            p.locator('#submit').click()
            click('edit:0')
            p.select_option('[name=action]','wave')
            p.locator('#submit').click()
            p.locator('dialog').wait_for(state='hidden')
            click('silent')
            p.wait_for_selector('[name=seconds]')
            p.locator('#submit').click()
            p.wait_for_timeout(700)
            assert not p.locator('#warning').text_content(), p.locator('#warning').text_content()
            p.wait_for_selector('[data-do="render:board"]')
            assert p.request.post(server.link+'set_mode',data={'project':k,'mode':'manual'}).status==403
            assert not errors,errors
            print("Nine pages, three widths, playback, 3D, provisional editing and timing passed")
        finally:
            browser.close()
            server.shutdown()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--plugin',type=Path,default=CODE/'plugins/storylight')
    parser.add_argument('--screenshots',action='store_true')
    args=parser.parse_args()
    k=next(i['id'] for i in e.dispatch('list_projects',{}) if i['title']=='Nova and the Star')
    if not any(x['id']=='nova' for x in app.snapshot(k)['catalog']):
        e.dispatch('export_model',dict(project=k,root='Nova',asset_id='nova',name='Nova',kind='character',frame=8))
    asyncio.run(asyncio.wait_for(check_plugin(args.plugin,k),timeout=40))
    dashboard(k,args.screenshots)
