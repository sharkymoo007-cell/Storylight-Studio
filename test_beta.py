"""CI suite. No Blender, credentials, personal profiles or recordings required."""
import json, os, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from jsonschema import Draft202012Validator, ValidationError
from setup_studio import VERSION, ROOT, snapshot

_tmp=tempfile.TemporaryDirectory()
library=Path(_tmp.name)
config=library/'settings.json'
config.write_text(json.dumps(dict(storage=str(library),blender='blender',quality='Draft',device='CPU')))
with patch.dict(os.environ,STORYLIGHT_CONFIG=str(config)):
    import engine_v2 as engine
    import worker_v2
    import render_v2
    from demo import STORY

def tearDownModule():
    _tmp.cleanup()

class Beta(unittest.TestCase):
    def setUp(self):
        skip=patch.object(engine,'spawn')
        self.spawn=skip.start()
        self.addCleanup(skip.stop)
        self.k=engine.dispatch('create_project',dict(title='Test',story=STORY))['project']

    def call(self,tool,**args):
        return engine.dispatch(tool,dict(project=self.k,**args))

    def timed(self):
        self.call('time_silent',seconds=1)

    def test_schemas(self):
        self.assertEqual(len(engine.SCHEMAS),28)
        for schema in engine.SCHEMAS.values():
            Draft202012Validator.check_schema(schema['inputSchema'])
        manifest=json.loads((ROOT/'plugins/storylight/plugin.json').read_text())
        self.assertEqual(manifest['version'],VERSION)
        self.assertEqual(manifest['license'],'GPL-3.0-or-later')

    def test_story(self):
        plan=self.call('inspect_scene')['plan']
        self.assertEqual(plan['actors'][0]['kind'],'robot')
        self.assertEqual(plan['shots'][2]['prop']['owner'],0)
        self.assertTrue(plan['shots'][2]['night'])

    def test_invalid_timing(self):
        with self.assertRaises(ValidationError):self.call('time_silent',seconds=0)
        with self.assertRaises(ValueError):self.call('queue_render',options={'mode':'build'})

    def test_timing_lock(self):
        self.timed()
        p=self.call('inspect_scene')['plan']
        self.assertEqual(p['shots'][-1]['last'],24)
        with self.assertRaises(ValueError):self.call('update_plan',plan=p)

    def test_series(self):
        ep=engine.dispatch('create_series',dict(series='Season',episodes=[
            dict(title='A',story=STORY),dict(title='B',story='Nova jumped.')]))
        self.assertEqual(*[engine.dispatch('inspect_scene',dict(project=p['project']))['plan']['actors'] for p in ep])
        self.assertTrue(all('needs' in r for r in engine.dispatch('run_series',dict(series='Season'))))

    def test_approval(self):
        self.timed()
        j=self.call('queue_render',options={'mode':'build'})
        self.assertEqual(j['state'],'waiting')
        self.call('approve',stage='storyboard')
        self.assertEqual(self.call('get_progress')['jobs'][0]['state'],'waiting')
        self.call('approve',stage='animatic')
        self.assertEqual(self.call('get_progress')['jobs'][0]['state'],'queued')
        engine.dispatch('control_job',dict(id=j['id'],action='cancel'))

    def test_notes(self):
        self.timed()
        with self.assertRaises(ValueError):self.call('annotate',shot=1,frame=9,text='Outside')
        note=self.call('annotate',shot=1,frame=7,text='Color',rect=[0,0,.2,.2])
        engine.dispatch('resolve_note',dict(id=note['id']))
        self.assertTrue(self.call('get_progress')['notes'][0]['resolved'])

    def test_archive(self):
        self.timed()
        with zipfile.ZipFile(self.call('archive_project')['path']) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('storyboard.json',z.namelist())
            self.assertNotIn('settings.json',z.namelist())

    def test_interruption(self):
        self.timed()
        self.call('set_mode',mode='autonomous')
        job=self.call('queue_render',options={'mode':'board'})
        with engine.dbopen() as db:
            db.execute("UPDATE jobs SET state='running',worker=1 WHERE id=?",(job['id'],))
        with patch.object(engine,'worker_active',return_value=False):
            self.assertEqual(self.call('get_progress')['jobs'][0]['state'],'interrupted')
        for action in ('resume','cancel'):
            engine.dispatch('control_job',dict(id=job['id'],action=action))
        self.assertEqual(self.call('get_progress')['jobs'][0]['state'],'cancelled')

    def test_assets(self):
        self.call('register_asset',kind='world',name='Field')
        with self.assertRaises(ValueError):self.call('register_asset',kind='world',name='Other',path=str(config))
        with self.assertRaises(ValueError):self.call('register_asset',kind='world',name='Other',path=str(ROOT/'requirements.txt'))

    def test_crew_and_mix(self):
        self.call('assign_role',role='Director',assignment='Check',state='planned')
        self.call('set_mix',voice_db=-1,music_db=-4,effects_db=0)
        d=self.call('get_progress')
        self.assertEqual(d['roles'][0]['role'],'Director')
        self.assertEqual(json.loads(d['project']['mix'])['voice_db'],-1)

    def test_fork(self):
        branch=self.call('fork_project',title='New')
        self.timed()
        self.assertNotIn('fps',engine.dispatch('inspect_scene',dict(project=branch['project']))['plan'])

    def test_version_guard(self):
        with self.assertRaises(ValueError):self.call('select_version',id=987654)
        with self.assertRaises(ValueError):render_v2.validate(dict(mode='invalid'))

    def test_backup(self):
        with tempfile.TemporaryDirectory() as target:
            snapshot(library,Path(target))
            self.assertTrue((Path(target)/'studio.db').is_file())

    def test_migration(self):
        with engine.dbopen() as db:
            db.execute('PRAGMA user_version=0')
            db.execute('ALTER TABLE jobs DROP COLUMN after_job')
        engine.init()
        with engine.dbopen() as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)
            self.assertIn('after_job',[r[1] for r in db.execute('PRAGMA table_info(jobs)')])

    def test_newer_database(self):
        with engine.dbopen() as db:db.execute('PRAGMA user_version=99')
        try:
            with self.assertRaises(ValueError):engine.init()
        finally:
            with engine.dbopen() as db:db.execute('PRAGMA user_version=1')

if __name__=='__main__':unittest.main()
