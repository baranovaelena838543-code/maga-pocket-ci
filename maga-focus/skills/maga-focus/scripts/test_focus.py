import unittest
from focus import Audit, catalog, shortlist


class Checks(unittest.TestCase):
    def test_triage(self):
        def row(i, status, rev="r"):
            return dict(revision=rev,resource="ui",check="contrast",id=str(i),status=status,secret="private")
        rows=[row(i,"pass") for i in range(100)]+[row(1,"block"),row(2,"fail"),row(101,"block","old")]
        r=shortlist(rows,"r",5)
        self.assertEqual((r["unique"],r["remaining"],r["urgent"]),(100,95,2))
        self.assertEqual([x["id"] for x in r["items"][:2]],["1","2"])
        self.assertNotIn("private",str(r))
        self.assertEqual(r,shortlist(reversed(rows),"r",5))

    def test_pages(self):
        rows=[dict(revision="r",resource="a",check="b",id=str(i),status="block") for i in range(25)]
        pages=[shortlist(rows,"r",20,i) for i in [0,20]]
        self.assertEqual([p["remaining"] for p in pages],[5,0])
        self.assertEqual(len({x["id"] for p in pages for x in p["items"]}),25)

    def test_catalog(self):
        one="| [Example](https://example.org) | Forecast | No | Yes | Unknown |"
        rows=["### Animals",one.replace("Forecast","Weather").replace(".org",".xyz"),"### Weather",one,one,one.replace("No","`apiKey`").replace(".org",".com"),
              one.replace("Yes","No").replace(".org",".net"),"### Games",one.replace(".org",".io")]
        self.assertEqual(len(list(catalog(rows,"weather",True,5))),1)
        self.assertEqual(len(list(catalog(rows,"weather",False,5))),2)
        self.assertEqual(len(list(catalog(rows,"weather",False,1))),1)

    def test_seo(self):
        a=Audit()
        a.feed('<title>Title</title><h1>A</h1><h1>B</h1><img alt=""><img><meta name="ROBOTS" content="NOINDEX, follow">')
        r=a.report()
        self.assertTrue(r["noindex"])
        self.assertEqual(r["missing_alt"],1)
        self.assertEqual(r["counts"]["h1"],2)
        self.assertEqual(r["empty_or_absent"],["description","canonical"])


if __name__ == "__main__":
    unittest.main()
