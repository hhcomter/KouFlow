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
    def test_bilingual_explicit_routes(self):
        pairs = {
            "領域展開": "领域展开", "設定": "设定", "開燈": "开灯",
            "查證": "查证", "佈局": "布局", "規劃": "规划",
            "開工": "开工", "實作": "实作", "優化": "优化",
            "偵查": "侦查", "除錯": "除错", "審視": "审视",
            "審查": "审查", "驗": "验", "驗收": "验收", "測試": "测试",
            "對決": "对决", "盲測": "盲测", "升級": "升级",
            "進化": "进化", "沉澱": "沉淀", "吸收經驗": "吸收经验",
            "犯錯": "犯错", "節流": "节流", "衝": "冲", "加強": "加强",
        }
        for traditional, simplified in pairs.items():
            with self.subTest(simplified=simplified):
                expected = resolve("/Kou_" + traditional)
                actual = resolve("/Kou_" + simplified)
                self.assertEqual(actual, expected)
    def test_bilingual_natural_active_and_context(self):
        for traditional, simplified in (("繼續", "继续"), ("節流", "节流"), ("省額度", "省额度"), ("犯錯", "犯错")):
            with self.subTest(simplified=simplified):
                self.assertEqual(resolve(simplified, True), resolve(traditional, True))
                self.assertNotEqual(resolve(simplified)["status"], "explicit")
        for value in ("不要执行/Kou_开灯", "/Kou_审视 是什么意思？", "举例：/Kou_验收", "先暂停 /Kou_升级"):
            self.assertNotEqual(resolve(value, True)["status"], "explicit", value)
        for value in ("我想开灯", "游戏里的开灯按钮", "今天犯错了"):
            self.assertEqual(resolve(value, True)["status"], "semantic", value)
    def test_suffix_natural_no_space(self):
        self.assertEqual(resolve("你的視頻故事不好看/kou")["id"],"navigate")
        self.assertEqual(resolve("你的視頻故事不好看/kou")["status"],"explicit")
    def test_suffix_natural_with_space(self):
        self.assertEqual(resolve("先幫我理解故事 /Kou_開燈")["id"],"understand")
    def test_suffix_english_with_space(self):
        self.assertEqual(resolve("review this /Kou_Rush")["mode"],"rush")
    def test_suffix_go_with_context(self):
        self.assertEqual(resolve("照剛剛推薦做/Kou_Go",True)["mode"],"continue")
    def test_suffix_unknown(self):
        self.assertEqual(resolve("幫我執行/Kou_不存在")["status"],"unknown")
    def test_suffix_not_path(self):
        for value in ("https://example.org/kou","請看 D:/docs/kou","請開啟/資料夾/kou","example/kou","請開啟./kou"):
            self.assertNotEqual(resolve(value)["status"],"explicit",value)
    def test_suffix_not_quoted(self):
        for value in ('他說「請幫我做/kou」','舉例：你的影片不好看/kou','請說明指令 /Kou','怎麼用 /Kou','他打了 `/kou`'):
            self.assertNotEqual(resolve(value)["status"],"explicit",value)
    def test_suffix_multiple_context(self):
        self.assertEqual(resolve("先理解 /Kou_理解 再 /Kou_迭代")["status"],"context")
    def test_bare_kou_navigate(self):
        for value in ("Kou","ＫＯＵ","Kou！","Kou流"):
            self.assertEqual(resolve(value)["id"],"navigate",value)
    def test_active_shortcut_trailing_punctuation(self):
        for value in ("Go!","go go。","Rush！","衝。"):
            self.assertEqual(resolve(value,True)["status"],"active-alias",value)
        self.assertNotEqual(resolve("Go?",True)["status"],"active-alias")
        self.assertNotEqual(resolve("Go!",False)["status"],"active-alias")
    def test_norm_separator(self):
        for value in ("幫我改一下，/Kou","幫我改一下，/Kou_Rush！"):
            self.assertEqual(resolve(value)["status"],"explicit",value)
    def test_stop_command_is_context(self):
        for value in ("不要執行/Kou_Go","停止 /Kou_Rush","/Kou_Go 先暫停，別執行","/Kou_Go，取消","do not run /Kou_Rush","先不要做 /Kou_Go","不用 /Kou_Rush"):
            self.assertEqual(resolve(value,True)["status"],"context",value)
    def test_command_discussion_is_context(self):
        for value in ("/Kou 是什麼意思？","/Kou_Rush 是例子","what is /Kou?","explain /Kou","how to use /Kou","幫我說明/Kou_Rush","只要解釋 /Kou_Rush"):
            self.assertEqual(resolve(value)["status"],"context",value)
    def test_shell_and_url_are_not_commands(self):
        for value in ("請讀 C:/kou","請讀 D：/kou","https://example.org?/kou","https://example.org:/kou","GET /kou","curl /kou","cd /kou"):
            self.assertNotEqual(resolve(value)["status"],"explicit",value)
    def test_valid_task_with_constraints(self):
        for value in ("請你研究停止條件 /Kou_Rush","不要改UI，只修bug /Kou_Rush","/Kou_Rush：請研究不要浪費額度的方式"):
            self.assertEqual(resolve(value)["status"],"explicit",value)
    def test_more_modifier_explicit(self):
        for value in ("/Kou_More","/Kou_更多","幫我深入研究/Kou_More"):
            answer=resolve(value, True)
            self.assertEqual(answer["mode"],"more",value)
            self.assertEqual(answer["status"],"explicit",value)
    def test_more_active_only(self):
        for value in ("More","更多","加強","加强","增大","加大！"):
            self.assertEqual(resolve(value,True)["mode"],"more",value)
            self.assertNotEqual(resolve(value,False)["status"],"active-alias",value)
    def test_more_normal_text_not_modifier(self):
        for value in ("加大UI","更多圖片","你說的More是什麼意思","不要執行/Kou_More","說明 /Kou_More"):
            self.assertNotEqual(resolve(value,True).get("mode"),"more",value)
    def test_router_composition_entry(self):
        r=resolve("/kou 深度搜索 rush 佈局 go")
        self.assertEqual(r["status"],"chain")
        self.assertEqual([x["id"] for x in r["steps"]],["research","plan","navigate"])
        self.assertTrue(r["steps"][0]["rush"])
        self.assertEqual(r["steps"][-1]["mode"],"continue")
    def test_router_more_scope(self):
        r=resolve("/kou 深度搜索 more 佈局 go")
        self.assertEqual([s["more"] for s in r["steps"]],[False,True,False])
        r=resolve("/kou 全部 加強 深度搜索 佈局 go")
        self.assertEqual([s["more"] for s in r["steps"]],[True,True,True])
    def test_router_chain_cancel(self):
        r=resolve("/kou 深度搜索 rush 佈局 go: 先不要執行")
        self.assertEqual(r["status"],"context")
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
    def test_distill_explicit_and_active(self):
        for name in ("沉澱", "沉淀"):
            explicit = resolve("/Kou_" + name)
            self.assertEqual(explicit["id"], "evolve")
            self.assertEqual(explicit["mode"], "distill")
            self.assertIn("authorization", explicit["action"])
            self.assertEqual(resolve(name, True)["mode"], "distill")
            self.assertEqual(resolve(name, False)["status"], "semantic")
            self.assertEqual(resolve(name + "。", True)["mode"], "distill")
        self.assertEqual(resolve("/Kou_升級")["mode"], "task")
        self.assertEqual(resolve("/Kou_犯錯")["mode"], "task")
    def test_distill_no_false_invocation(self):
        for text in ("今天需要沉澱一下", "我想沉淀心情", "沉澱？",
                     "「沉澱」是什麼意思", "先不要沉澱", "不要執行 /Kou_沉澱",
                     "/Kou_沉澱 是什麼意思", "/Kou_沉澱？", "https://example.com/Kou_沉澱"):
            self.assertNotEqual(resolve(text, True).get("mode"), "distill", text)
    def test_market_submode(self):
        for alias in ("市場","市场","跨境","在地化","本地化","市場研究","市场研究"):
            r=resolve("/Kou_"+alias+"：題目：機台娛樂；美國拉斯維加斯；台灣")
            self.assertEqual((r["id"],r["mode"],r["reference"]),("research","market","references/market-localization.md"),alias)
            self.assertIn("authorization",r["action"])
            self.assertEqual(resolve(alias,True)["mode"],"market")
            self.assertEqual(resolve(alias,False)["status"],"semantic")
        self.assertEqual(resolve("/Kou_深度搜索")["reference"],"references/understand-research.md")
    def test_market_no_false_activation(self):
        for x in ("市場行情怎麼樣","台灣市場","今天想做在地化","市場？","/Kou_市場？",
                  "不要執行 /Kou_市場","/Kou_市場 是什麼意思","「/Kou_市場」的用法",
                  "https://example.com/Kou_市場","curl /Kou_市場"):
            self.assertNotEqual(resolve(x,True).get("mode"),"market",x)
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
