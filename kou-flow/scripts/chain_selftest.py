"""User-facing composable command grammar regression fixtures."""
import unittest
from chain import resolve_chain


class ChainTests(unittest.TestCase):
    def steps(self,text):
        answer=resolve_chain(text)
        self.assertEqual(answer["status"],"chain",text)
        return [(x["id"],x["rush"],x["mode"]) for x in answer["steps"]]
    def test_bilingual_chain_equivalence(self):
        for traditional, simplified in (
            ("/Kou 開燈 查證 規劃 審視 驗收 Go", "/Kou 开灯 查证 规划 审视 验收 Go"),
            ("/Kou 開燈 查證 規劃 審視 驗收 Go", "/Kou 开灯 查證 规划 審視 验收 Go"),
            ("/Kou 全部 加強 偵查 升級 Go", "/Kou 全部 加强 侦查 升级 Go"),
            ("/Kou_領域展開 /Kou_迭代 /Kou_對決 Go", "/Kou_领域展开 /Kou_迭代 /Kou_对决 Go"),
        ):
            with self.subTest(simplified=simplified):
                expected=resolve_chain(traditional)
                self.assertEqual(expected["status"],"chain")
                self.assertEqual(resolve_chain(simplified),expected)
        self.assertEqual(resolve_chain("/Kou 开灯 验收 Go: 先别执行")["status"],"context")
        self.assertEqual(resolve_chain("/Kou 开灯 验收 Go: 不要改UI，只修bug")["status"],"chain")
    def test_distill_chain_mode(self):
        self.assertEqual(self.steps("/Kou 驗 沉澱"), [("verify", False, "task"), ("evolve", False, "distill")])
        self.assertEqual(self.steps("/Kou 验 沉淀"), [("verify", False, "task"), ("evolve", False, "distill")])
        self.assertEqual(self.steps("/Kou 沉澱 Rush"), [("evolve", True, "distill")])
        self.assertEqual(self.steps("/Kou 沉澱 升級 Go"), [("evolve", False, "distill"), ("evolve", False, "task"), ("navigate", False, "continue")])
        self.assertEqual(resolve_chain("/Kou 沉澱: 先不要執行")["status"],"context")
    def test_market_chain(self):
        r=resolve_chain("/kou More 市場 Rush 佈局 Go：美國拉斯維加斯 → 台灣，遊戲機台玩法")
        self.assertEqual(r["status"],"chain")
        self.assertEqual([(x["id"],x["mode"]) for x in r["steps"]],[("research","market"),("plan","task"),("navigate","continue")])
        self.assertEqual(r["steps"][0]["reference"],"references/market-localization.md")
        self.assertTrue(r["steps"][0]["rush"])
        self.assertTrue(r["steps"][0]["more"])
        self.assertEqual(resolve_chain("/kou 市场: 先不要执行")["status"],"context")
    def test_user_example(self):
        self.assertEqual(self.steps("/kou \u6df1\u5ea6\u641c\u7d22 rush \u4f48\u5c40 go"),
                         [("research",True,"task"),("plan",False,"task"),("navigate",False,"continue")])
    def test_aliases(self):
        self.assertEqual(self.steps("/kou \u67e5\u8b49 swarm \u898f\u5283 Go"),
                         [("research",True,"task"),("plan",False,"task"),("navigate",False,"continue")])
    def test_explicit_slash_tokens(self):
        self.assertEqual(self.steps("/Kou_\u6df1\u5ea6\u641c\u7d22 /Kou_\u4f48\u5c40 /Kou_Go"),
                         [("research",False,"task"),("plan",False,"task"),("navigate",False,"continue")])
    def test_native_prefix(self):
        self.assertEqual(self.steps("$kou-flow /kou \u7406\u89e3 \u4f48\u5c40"),
                         [("understand",False,"task"),("plan",False,"task")])
    def test_nfkc_casefold(self):
        self.assertEqual(self.steps("\uff0f\uff2b\uff4f\uff55 \u67e5\u8b49 \uff32\uff35\uff33\uff28 GO"),
                         [("research",True,"task"),("navigate",False,"continue")])
    def test_rush_before_first_applies_next(self):
        self.assertEqual(self.steps("/kou Rush \u67e5\u8b49 \u898f\u5283"),
                         [("research",True,"task"),("plan",False,"task")])
    def test_distinct_stage_modifiers(self):
        self.assertEqual(self.steps("/kou rush \u67e5\u8b49 \u898f\u5283 rush"),
                         [("research",True,"task"),("plan",True,"task")])
    def test_one_go_after_anchor(self):
        self.assertEqual(self.steps("/kou go"),[("navigate",False,"continue")])
    def test_go_repeated(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go go")["status"],"context")
    def test_go_not_last(self):
        self.assertEqual(resolve_chain("/kou go \u67e5\u8b49")["status"],"context")
    def test_rush_repeated(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 rush swarm \u898f\u5283")["status"],"context")
    def test_rush_without_stage(self):
        self.assertEqual(resolve_chain("/kou rush go")["status"],"context")
    def test_quote_defer(self):
        self.assertNotEqual((resolve_chain('"/kou \u67e5\u8b49 go"') or {}).get("status"),"chain")
        self.assertEqual(resolve_chain('/kou \u67e5\u8b49 "go"')["status"],"context")
    def test_path_defer(self):
        self.assertIsNone(resolve_chain("https://x.com/kou \u67e5\u8b49 go"))
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 D:/kou go")["status"],"context")
    def test_question_defer(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go \u662f\u4ec0\u9ebc\u610f\u601d\uff1f")["status"],"context")
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go?")["status"],"context")
    def test_stop_defer(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go \u505c\u6b62")["status"],"context")
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go: \u5148\u5225\u57f7\u884c")["status"],"context")
    def test_unknown_defer(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 \u4e82\u53d6\u540d go")["status"],"context")
        self.assertEqual(resolve_chain("/Kou_\u67e5\u8b49 /Kou_fake /Kou_Go")["status"],"context")
    def test_goal_preserved(self):
        result=resolve_chain("/kou \u67e5\u8b49 \u898f\u5283 go\uff1a  Fix UI/ABC in D:/Projects")
        self.assertEqual(result["goal"],"Fix UI/ABC in D:/Projects")
        self.assertEqual(result["status"],"chain")
    def test_no_goal_uses_context(self):
        self.assertIsNone(resolve_chain("/kou \u67e5\u8b49 go")["goal"])
        self.assertIn("authorization",resolve_chain("/kou \u67e5\u8b49 go")["action"])
    def test_goal_command_mention_defer(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go: what does /Kou mean?")["status"],"context")
    def test_normal_single_command_not_intercepted(self):
        self.assertIsNone(resolve_chain("/kou"))
        self.assertIsNone(resolve_chain("/Kou_\u67e5\u8b49"))
        self.assertIsNone(resolve_chain("/Kou_\u9a57 \u8acb\u770b\u756b\u9762"))
        self.assertIsNone(resolve_chain("ordinary chat /kou"))
    def test_multiple_stage_freeform_defer(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 \u898f\u5283 \u5e6b\u6211\u6539\u6e38\u6232")["status"],"context")
    def test_goal_negative_constraint_allowed(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 \u898f\u5283: \u4e0d\u8981\u6539UI\uff0c\u53ea\u4feebug")["status"],"chain")
    def test_bare_slash_anchor_mid_chain_invalid(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 /kou \u898f\u5283")["status"],"context")

    def test_user_more_exact(self):
        result=resolve_chain("/kou \u52a0\u5927 rush more \u6df1\u5ea6\u641c\u7d22 \u5347\u7d1a")
        self.assertEqual(result["status"],"chain")
        self.assertEqual([(s["id"],s["more"],s["rush"]) for s in result["steps"]],
                         [("research",True,True),("evolve",False,False)])
    def test_more_prefix_next_stage(self):
        result=resolve_chain("/kou \u6df1\u5ea6\u641c\u7d22 more rush \u4f48\u5c40 go")
        self.assertEqual([(s["id"],s["more"],s["rush"]) for s in result["steps"]],
                         [("research",False,True),("plan",True,False),("navigate",False,False)])
    def test_more_economy_conflict(self):
        for text in ("/kou more \u7701 go","/kou all more \u7701 go"):
            self.assertEqual(resolve_chain(text)["status"],"context")
    def test_more_current_round_not_go(self):
        result=resolve_chain("/kou more \u52a0\u5927")
        self.assertEqual([(s["id"],s["mode"],s["more"]) for s in result["steps"]],
                         [("more","modifier",True)])
    def test_more_no_natural_adjective_trigger(self):
        self.assertIsNone(resolve_chain("/kou \u52a0\u5927UI"))
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 \u52a0\u5927UI go")["status"],"context")
    def test_more_cannot_follow_go(self):
        self.assertEqual(resolve_chain("/kou \u67e5\u8b49 go more")["status"],"context")
    def test_more_scoped_to_economy_stage_only(self):
        result=resolve_chain("/kou more \u67e5\u8b49 \u7701 go")
        self.assertEqual(result["status"],"chain")
        self.assertTrue(result["steps"][0]["more"])
        self.assertFalse(result["steps"][1]["more"])
    def test_more_slash_alias(self):
        result=resolve_chain("/kou \u67e5\u8b49 /Kou_\u52a0\u5f37 \u898f\u5283")
        self.assertFalse(result["steps"][0]["more"])
        self.assertTrue(result["steps"][1]["more"])

    def test_more_prefix_first_only(self):
        result=resolve_chain("/kou more \u6df1\u5ea6\u641c\u7d22 rush \u4f48\u5c40 go")
        self.assertEqual([(s["id"],s["more"],s["rush"]) for s in result["steps"]],
                         [("research",True,True),("plan",False,False),("navigate",False,False)])
    def test_all_more_entire_bounded_chain(self):
        for text in ("/kou all more \u6df1\u5ea6\u641c\u7d22 \u4f48\u5c40 go",
                     "/kou \u5168\u90e8 \u52a0\u5f37 \u6df1\u5ea6\u641c\u7d22 \u4f48\u5c40 go"):
            result=resolve_chain(text)
            self.assertEqual(result["status"],"chain")
            self.assertEqual([(s["id"],s["more"]) for s in result["steps"]],
                             [("research",True),("plan",True),("navigate",True)])
    def test_all_more_requires_explicit_scope(self):
        for text in ("/kou all","/kou all \u67e5\u8b49 go","/kou more all more \u67e5\u8b49",
                     "/kou \u67e5\u8b49 all more \u898f\u5283","/kou all more","/kou all more go"):
            self.assertEqual(resolve_chain(text)["status"],"context",text)
    def test_more_trailing_requires_target(self):
        for text in ("/kou \u67e5\u8b49 more","/kou all more \u67e5\u8b49 more"):
            self.assertEqual(resolve_chain(text)["status"],"context",text)

    def test_more_prefix_go_only(self):
        result=resolve_chain("/kou \u6df1\u5ea6\u641c\u7d22 \u4f48\u5c40 more go")
        self.assertEqual(result["status"],"chain")
        self.assertEqual([(s["id"],s["more"]) for s in result["steps"]],
                         [("research",False),("plan",False),("navigate",True)])
    def test_more_go_current_round(self):
        result=resolve_chain("/kou more go")
        self.assertEqual(result["status"],"chain")
        self.assertEqual([(s["id"],s["mode"],s["more"]) for s in result["steps"]],
                         [("navigate","continue",True)])
        self.assertIsNone(result["goal"])
        self.assertIn("authorization",result["action"])
    def test_more_and_rush_distinct_stage(self):
        result=resolve_chain("/kou \u67e5\u8b49 more rush go")
        self.assertEqual([(s["id"],s["rush"],s["more"]) for s in result["steps"]],
                         [("research",True,False),("navigate",False,True)])
    def test_more_to_go_after_economy(self):
        result=resolve_chain("/kou \u7701 more go")
        self.assertEqual([(s["id"],s["more"]) for s in result["steps"]],
                         [("economy",False),("navigate",True)])

if __name__=="__main__":
    unittest.main(verbosity=2)
