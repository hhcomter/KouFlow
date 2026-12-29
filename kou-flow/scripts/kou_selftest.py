#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from route import resolve,REG
from profile_check import validate
ROOT=Path(__file__).resolve().parents[1]
class Routing(unittest.TestCase):
    def test_every_command_and_all_aliases(self):
        a=json.loads(REG.read_text(encoding='utf-8'))['routes']
        self.assertEqual(len(a),14)
        for row in a:
            for cmd in [row['command']]+['/Kou_'+x for x in row['aliases']]:
                self.assertEqual(resolve(cmd)['id'],row['id'],cmd)
            self.assertTrue((ROOT/row['reference']).is_file())
    def test_casefold(self): self.assertEqual(resolve('/kou_LIGHTON')['id'],'understand')
    def test_fullwidth(self): self.assertEqual(resolve('／Ｋｏｕ＿驗')['id'],'verify')
    def test_task_tail(self): self.assertEqual(resolve('/Kou_驗：看看是否正常')['id'],'verify')
    def test_native_prefix(self): self.assertEqual(resolve('使用 $kou-flow /Kou_開燈')['id'],'understand')
    def test_unknown(self): self.assertEqual(resolve('/Kou_亂取名')['status'],'unknown')
    def test_no_false_light(self): self.assertEqual(resolve('幫我打開遊戲的燈')['status'],'semantic')
    def test_no_false_token(self): self.assertEqual(resolve('Token')['status'],'semantic')
    def test_active_token(self): self.assertEqual(resolve('Token',True)['id'],'economy')
    def test_no_false_attention(self): self.assertEqual(resolve('注意人物方向',True)['status'],'semantic')
    def test_quote(self): self.assertEqual(resolve('「/Kou_省」是什麼意思')['status'],'context')
    def test_many(self): self.assertEqual(resolve('/Kou_理解 再 /Kou_佈局')['status'],'context')
    def test_go_mode(self): self.assertEqual(resolve('/Kou_Go')['mode'],'continue')
    def test_go_case(self): self.assertEqual(resolve('/kou_go')['mode'],'continue')
    def test_go_active_only(self):
        self.assertEqual(resolve('Go go')['status'],'semantic')
        self.assertEqual(resolve('Go go',True)['mode'],'continue')
    def test_ordinary_go_text(self): self.assertEqual(resolve('Go to the store',True)['status'],'semantic')
    def test_pause_not_go(self): self.assertEqual(resolve('暫停，別繼續',True)['status'],'semantic')
    def test_quoted_go(self): self.assertEqual(resolve('「Go」是什麼意思',True)['status'],'context')
    def test_rush_exact(self): self.assertEqual(resolve('/Kou_Rush')['mode'],'rush')
    def test_rush_chinese(self):
        for cmd in ('/Kou_衝','/Kou_沖','/Kou_冲','/Kou_swarm'):
            self.assertEqual(resolve(cmd)['id'],'rush')
    def test_rush_case_fold(self): self.assertEqual(resolve('/kou_RUSH')['mode'],'rush')
    def test_rush_active_aliases(self):
        for cmd in ('Rush','rush rush','衝','沖','冲','swarm'):
            self.assertEqual(resolve(cmd,True)['mode'],'rush')
    def test_rush_inactive_aliases(self):
        for cmd in ('Rush','衝','沖','冲','swarm'):
            self.assertEqual(resolve(cmd)['status'],'semantic')
    def test_rush_semantic(self): self.assertEqual(resolve('遊戲角色向前衝',True)['status'],'semantic')
    def test_rush_quoted(self): self.assertEqual(resolve('「Rush」是什麼意思',True)['status'],'context')
    def test_rush_stop(self): self.assertEqual(resolve('先別衝',True)['status'],'semantic')
    def test_rush_tail(self): self.assertEqual(resolve('/Kou_Rush：比較三種方案')['reference'],'references/rush.md')
    def test_rush_no_permission(self): self.assertIn('authorization',resolve('衝',True)['action'])
    def test_mistake_explicit(self): self.assertEqual(resolve('/Kou_犯錯')['id'],'evolve')
    def test_mistake_simplified(self): self.assertEqual(resolve('/Kou_犯错')['id'],'evolve')
    def test_mistake_active_only(self):
        self.assertEqual(resolve('犯錯',True)['id'],'evolve')
        self.assertEqual(resolve('犯錯')['status'],'semantic')
    def test_mistake_quoted(self): self.assertEqual(resolve('「犯錯」是什麼意思',True)['status'],'context')
    def test_mistake_ordinary(self): self.assertEqual(resolve('我今天犯錯了',True)['status'],'semantic')
    def test_mistake_no_permission(self): self.assertIn('authorization',resolve('/Kou_犯錯')['action'])
    def test_no_permission(self): self.assertIn('authorization',resolve('/Kou_迭代')['action'])
class Profile(unittest.TestCase):
    def setUp(self):self.p=json.loads((ROOT/'references/profile.template.json').read_text())
    def test_template(self):self.assertEqual(validate(self.p),[])
    def test_invalid_budget(self):self.p['budget']='unlimited';self.assertTrue(validate(self.p))
    def test_missing_role(self):del self.p['roles']['verify'];self.assertTrue(validate(self.p))
    def test_fake_model(self):self.p['roles']['build']['model']='imaginary';self.assertTrue(validate(self.p))
    def test_effort_requires_known(self):self.p['roles']['build']['effort']='max';self.assertTrue(validate(self.p))
    def test_fast_requires_known(self):self.p['roles']['build']['fast']=True;self.assertTrue(validate(self.p))
    def test_known_model(self):
        self.p['capabilities']['models']=[{'id':'fixture-model','efforts':['medium'],'fast':False}]
        self.p['roles']['build']={'model':'fixture-model','effort':'medium','fast':False};self.assertEqual(validate(self.p),[])
    def test_unsupported_effort(self):
        self.p['capabilities']['models']=[{'id':'fixture-model','efforts':['medium'],'fast':False}]
        self.p['roles']['build']={'model':'fixture-model','effort':'ultra','fast':False};self.assertTrue(validate(self.p))
    def test_unsupported_fast(self):
        self.p['capabilities']['models']=[{'id':'fixture-model','efforts':['medium'],'fast':False}]
        self.p['roles']['build']={'model':'fixture-model','effort':'medium','fast':True};self.assertTrue(validate(self.p))
if __name__=='__main__':unittest.main(verbosity=2)
