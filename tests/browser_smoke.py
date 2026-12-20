from pathlib import Path
import os,http.server,socketserver,threading
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'dist'),**kwargs)
 def log_message(self,*args):pass
with socketserver.TCPServer(('127.0.0.1',0),Handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.getenv("CHROME_BIN"));page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_address[1]}/');page.locator('#rows tr').first.wait_for(timeout=60000)
  page.set_viewport_size({'width':390,'height':844})
  year = page.locator('#years button:not(:disabled)').last
  year.click()
  assert page.input_value('#filter-listed_year') == year.get_attribute('data-year')
  assert year.get_attribute('aria-pressed') == 'true'
  year.click()
  assert not page.input_value('#filter-listed_year')
  page.locator('#filter-listed_year').select_option(index=1)
  assert page.locator('#years [aria-pressed="true"]').count() == 1
  page.fill('#query', 'sample')
  page.click('#reset-filters')
  assert not page.input_value('#query') and not page.input_value('#filter-listed_year')
  page.evaluate('scrollTo(0,0)')
  example=page.locator('.receipt summary')
  assert example.bounding_box()['y'] + example.bounding_box()['height'] < 844
  example.click()
  assert page.locator('.receipt details a').first.is_visible()
  assert page.locator('.receipt details a').first.get_attribute('href').startswith('https://')
  page.locator('.receipt a[href="#query"]').click()
  assert page.locator('#query').evaluate('e => e === document.activeElement')
  page.set_viewport_size({'width':1280,'height':900})
  page.locator('#query').fill('zzzz_no_such_record_5938');assert page.locator('#rows tr').count()==0;assert page.locator('#empty').is_visible()
  page.locator('#query').fill('');page.locator('#rows tr button').first.click();assert page.locator('#detail').is_visible()
  with page.expect_download() as download:page.locator('#export').click()
  assert download.value.suggested_filename.endswith('.csv')
  page.locator('#snapshot').select_option(index=1);page.locator('#rows tr').first.wait_for(timeout=60000)
  page.locator('#detail').evaluate('(el)=>el.hidden=true')
  page.locator('body').press('Control+Home');(ROOT/'browser-checks').mkdir(exist_ok=True);page.screenshot(path=str(ROOT/'browser-checks/desktop.png'),full_page=True)
  page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(ROOT/'browser-checks/mobile.png'),full_page=True)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), 'Mobile viewport overflow'
  page.fill('#query','sample text')
  page.locator('#tab-world').click()
  page.locator('#pair-count strong').wait_for()
  assert page.locator('#world').is_visible()
  assert not page.locator('#canada').is_visible()
  for w in [320,390,1280]:
   page.set_viewport_size({'width':w,'height':900})
   page.click('#example')
   assert page.input_value('#left')=='ca_dfatd_sema_sanctions'
   assert page.input_value('#right')=='gb_fcdo_sanctions'
   assert len(page.locator('#edition option').all())>=2
   page.select_option('#kind',label='Vessels')
   page.click('#swap')
   assert page.input_value('#right')=='ca_dfatd_sema_sanctions'
   page.select_option('#measure',value='union')
   page.locator('#series button').last.click()
   assert 'type=Vessels' in page.url and 'metric=union' in page.url
   page.fill('#find-list','No_match_ferret710')
   assert page.locator('#ranked button').count()==0
   page.fill('#find-list','Canada')
   page.locator('#ranked button').first.click()
   page.click('#random')
   assert page.input_value('#left')!=page.input_value('#right')
   page.click('#similar')
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), 'Comparison overflow'
   page.click('#example')
   page.locator('body').press('Control+Home')
   page.screenshot(path=str(ROOT/'browser-checks'/f'world-{w}.png'),full_page=True)
  with page.expect_download() as csv:page.click('#world-csv')
  assert 'CC BY-NC 4.0' in csv.value.path().read_text()
  page.click('#tab-canada')
  assert page.input_value('#query')=='sample text'
  page.go_back()
  page.locator('#world').wait_for()
  page.reload()
  page.locator('#pair-count strong').wait_for()
  assert page.locator('#world-method a').first.get_attribute('href').startswith('https://')
  assert not errors,errors
  browser.close()
 server.shutdown()
print('Desktop/mobile flows and CSV passed')
