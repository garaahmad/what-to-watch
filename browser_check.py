import os,threading
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect
from server import Handler
from catalog import demo
def run():
    folder=Path('screenshots');folder.mkdir(exist_ok=True)
    http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    home=f'http://127.0.0.1:{http.server_port}'
    with sync_playwright() as pw,patch.dict(os.environ,{'GEMINI_API_KEY':'','CATALOG_API_KEY':''}):
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox'])
        for w,h,label in [(1366,900,'laptop'),(390,844,'mobile')]:
            ctx=browser.new_context(viewport={'width':w,'height':h},permissions=['clipboard-read','clipboard-write'])
            page=ctx.new_page();page.goto(home)
            assert page.request.get(home+'/healthz').text()=='ok'
            assert page.request.get(home+'/.env').status==404
            expect(page.get_by_text('فلسطين',exact=True).last).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not page.locator('a[target]').count()
            page.screenshot(path=str(folder/(label+'.png')),full_page=True)
            page.locator('article a').first.click();assert '/title?' in page.url
            page.screenshot(path=str(folder/(label+'-details.png')),full_page=True)
            page.goto(home+'/?lang=ko');page.get_by_text('شاهدته ✓').first.click()
            assert page.locator('article').count()==1
            page.locator('.chips a').last.click();assert page.locator('article').count()==2
            page.select_option('select[name=region]','us');page.get_by_role('button',name='تطبيق').click()
            expect(page.locator('.notice')).to_contain_text('غير متصل')
            page.goto(home+'/?term=nothingmatches');assert not page.locator('article').count()
            with patch('server.search',return_value=(demo()[:1],'','outage')):
                page.goto(home);expect(page.locator('.notice')).to_contain_text('تعذّر')
                assert not page.locator('a[target]').count()
            with patch('server.search',return_value=([],'','live')):
                page.goto(home);expect(page.get_by_text('لا توجد نتائج',exact=False)).to_be_visible()
            row=dict(demo()[0],link='https://www.netflix.com/title/123')
            with patch('server.search',return_value=([row],'','live')):
                ctx.route('https://www.netflix.com/**',lambda route:route.fulfill(body='intercepted fixture'))
                page.goto(home);page.locator('article').hover()
                for button,value in [('نسخ الاسم',row['title']),('نسخ رابط نتفليكس',row['link'])]:
                    page.get_by_role('button',name=button).click();expect(page.locator('#toast')).to_contain_text('تم نسخ')
                    assert page.evaluate('navigator.clipboard.readText()')==value and len(ctx.pages)==1
                for selector in ['.poster a','.actions a[target]']:
                    with page.expect_popup() as pop:page.locator(selector).click()
                    pop.value.wait_for_load_state();assert pop.value.url==row['link'];pop.value.close()
            ctx.close()
        browser.close();http.shutdown()
    print('Laptop and mobile scenarios passed.')
if __name__=='__main__':run()
