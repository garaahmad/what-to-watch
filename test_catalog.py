import unittest
from unittest.mock import patch
from catalog import Live,search,interpret
from server import render
class CatalogTests(unittest.TestCase):
    def setUp(self):
        p=patch.dict('os.environ',{'CATALOG_API_KEY':'','GEMINI_API_KEY':''});p.start();self.addCleanup(p.stop)
    def test_region(self):
        self.assertEqual(search({})[2],'unsupported')
        self.assertEqual(search({'region':'us'})[2],'unverified')
    def test_joint_filters(self):
        self.assertEqual([r['id'] for r in search({'lang':'ko','exclude':'d3'})[0]],['d1'])
    def test_parser(self):
        self.assertEqual(interpret('مسلسل زومبي كوري')[0],dict(type='series',theme='zombies',lang='ko'))
        self.assertEqual(interpret('space movies')[0],dict(type='movie',theme='space'))
    def test_gemini_outage(self):
        with patch.dict('os.environ',GEMINI_API_KEY='unit-test'),patch('catalog.request',side_effect=TimeoutError):
            self.assertEqual(interpret('فضاء')[0],{'theme':'space'})
    def test_pagination(self):
        first,c,_=search({});second,_,_=search({'cursor':c});self.assertFalse({x['id'] for x in first}&{x['id'] for x in second})
    def test_empty_outage(self):
        with patch.object(Live,'fetch',return_value=([],'','live')):
            self.assertEqual(search({},Live()),([], '', 'live'))
        with patch.object(Live,'fetch',side_effect=TimeoutError):
            self.assertEqual(search({},Live())[2],'outage')
    def test_live_offer(self):
        show=dict(id='tt01',title='Example',showType='movie',releaseYear=2020,genres=[],cast=[],overview='space',rating=80,streamingOptions={})
        offer=dict(service={'id':'netflix'},type='subscription',link='https://www.netflix.com/title/123')
        source=Live()
        for region,link,expected in [('us',offer['link'],offer['link']),('us','https://netflix.com.fake/title/123',''),('ps',offer['link'],None)]:
            show['streamingOptions']={region:[dict(offer,link=link)]}
            with patch.object(source,'get',side_effect=[{'us':{'services':[{'id':'netflix'}]}},{'shows':[show]}]):
                rows,_,_=source.fetch('us','',{})
                self.assertEqual(rows[0]['link'] if rows else None,expected)
    def test_private_config(self):
        with patch.dict('os.environ',GEMINI_API_KEY='private-test-marker'):
            self.assertNotIn('private-test-marker',render({},'/'))
