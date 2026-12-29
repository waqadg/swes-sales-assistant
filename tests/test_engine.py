import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
from swes import tools
from swes.engine import Engine,REGISTRY

class EngineTests(unittest.TestCase):
    def test_calculator(self):
        r=Engine().run("Calculate 500*80-500*55-3000")
        self.assertEqual(r["answer"]["result"],9500)
        self.assertEqual(r["trace"][0]["tool"],"calculator")
    def test_safe_math(self):
        for expr in ["__import__('os')","2**100","1/0","[1,2]"]:
            with self.subTest(expr=expr), self.assertRaises(Exception): tools.calculate(expr)
    def test_recovery(self):
        r=Engine().run("recovery demo")
        self.assertEqual(r["status"],"complete")
        self.assertEqual(r["answer"]["quantity"],2000)
        self.assertEqual([x["status"] for x in r["trace"]],["error","ok"])
    def test_direct_recovery(self):
        r=Engine().run("convert",first_action={"tool":"unit_conversion","args":{"quantity":3,"source_unit":"tons","target_unit":"kg"}})
        self.assertEqual(r["answer"]["quantity"],3000)
    def test_api_fixture(self):
        with patch("swes.tools.http_json",return_value={"results":[{"name":"Lahore","country":"Pakistan","latitude":31.5,"longitude":74.3}]}):
            r=Engine().run("Geocode Lahore",mode="live")
        self.assertEqual(r["status"],"complete")
        self.assertEqual(r["answer"]["locations"][0]["country"],"Pakistan")
    def test_api_retry(self):
        fixture={"results":[{"name":"Lahore","country":"Pakistan"}]}
        with patch("swes.tools.http_json",side_effect=[urllib.error.URLError("simulated"),fixture]):
            r=Engine().run("Geocode Lahore",mode="live")
        self.assertEqual([x["status"] for x in r["trace"]],["error","ok"])
    def test_api_no_results(self):
        with patch("swes.tools.http_json",return_value={"results":[]}):
            r=Engine().run("Geocode Lahore",mode="live")
        self.assertEqual(r["status"],"error")
    def test_no_live_in_demo(self):
        r=Engine().run("geocode",mode="demo",first_action={"tool":"external_api","args":{"city":"Lahore"}})
        self.assertEqual(r["status"],"error")
    def test_demo_label(self):
        self.assertTrue(Engine().run("Geocode Lahore","demo")["answer"]["source"].startswith("SYNTHETIC"))
    def test_waste(self):
        s=tools.classify("steel and used oil and batteries")["streams"]
        self.assertEqual(len(s),3)
        self.assertIn("Potentially hazardous", [x["hazard_status"] for x in s])
    def test_industry_indication(self):
        r=tools.classify(industry="textile")
        self.assertIn("not confirmed",r["streams"][0]["evidence"])
    def test_profit(self):
        r=tools.profit(500,purchase_rate=55,resale_rate=80,transport=3000)
        self.assertEqual(r["profit"],9500); self.assertEqual(r["margin_pct"],23.75)
    def test_service_model(self):
        self.assertEqual(tools.profit(100,service_rate=30,disposal=1200)["profit"],1800)
    def test_no_divide_by_zero(self):
        self.assertIsNone(tools.profit(0)["margin_pct"])
    def test_unknown_lead(self):
        self.assertEqual(tools.score()["priority"],"Insufficient information")
    def test_bad_quantity(self):
        with self.assertRaises(ValueError): tools.profit(-5)
    def test_tool_unknown(self):
        self.assertEqual(Engine().run("bad",first_action={"tool":"unknown","args":{}})["status"],"error")
    def test_iteration_limit(self):
        r=Engine(planner=lambda *_:{"tool":"calculator","args":{"expression":"2+2"}},max_steps=2).run("repeat")
        self.assertEqual(r["status"],"limit")
    def test_multi_tool_planning(self):
        def planner(request,history,mode):
            if not history:return {"tool":"calculator","args":{"expression":"500*80"}}
            if len(history)==1:return {"tool":"profitability","args":{"quantity":500,"resale_rate":80,"purchase_rate":55}}
            return {"final":history[-1]["result"]}
        r=Engine(planner=planner).run("sales estimate")
        self.assertEqual(r["answer"]["profit"],12500)
        self.assertEqual(len(r["trace"]),2)
    def test_draft(self):
        self.assertIn("not sent",tools.pitch("Example","Textile","cardboard")["status"])
    def test_quotation(self):
        self.assertEqual(tools.quotation("Example",1,"tonne",purchase_rate=80)["scrap_purchase_value_pkr"],80000)
    def test_database_csv(self):
        with tempfile.TemporaryDirectory() as path,patch("swes.tools.DB",Path(path)/"test.db"):
            self.assertEqual(tools.import_csv("name,industry\nTest A,textile\n")["imported"],1)
            self.assertEqual(tools.clients("textile")[0]["name"],"Test A")
    def test_live_search_fixture(self):
        with patch.dict("os.environ",{"BRAVE_API_KEY":"test"}),patch("swes.tools.http_json",return_value={"web":{"results":[{"title":"Example company","url":"https://example.com"}]}}):
            r=tools.discover("textile",source="live")
        self.assertEqual(r["clients"][0]["waste"],"Unknown — confirm with client")
if __name__=="__main__": unittest.main()
