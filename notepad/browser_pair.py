"""Run both served applications in local Chromium. Requires Playwright and chromium."""
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright
import logical_shell, browser_host

def run(browser,module):
    with module.LocalHost(('127.0.0.1',0),module.Handler) as server:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        page=browser.new_page(accept_downloads=True)
        page.set_default_timeout(5000)
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        outcomes=[]
        answers=[]
        def dialog(d):
            answer=answers.pop(0)
            if answer is False:d.dismiss()
            elif answer is True:d.accept()
            else:d.accept(answer)
        page.on('dialog',dialog)
        def ready(expression):
            import time
            end=time.monotonic()+5
            while not page.evaluate(expression):
                if time.monotonic()>end:raise TimeoutError((expression,errors))
                page.wait_for_timeout(15)
        def observe(step):
            ready('!busy')
            with server.lock:
                machine=server.machine
                state=machine.logical_state()
            assert page.input_value('#editor')==state['text'],step
            assert page.inner_text('#filename')==(state['active_path'] or 'Untitled · virtual')
            assert page.inner_text('#dirty')==('Unsaved' if state['text']!=state['clean_baseline'] else 'Saved (virtual)')
            assert not answers and not errors,(answers,errors)
            outcomes.append((step,state,page.inner_text('#counts'),machine.last_packet))
            print(module.__name__,step,'ok',flush=True)
        def click(name,*responses):
            answers.extend(responses)
            page.click('#'+name)
            if name=='reset' and responses==(True,):ready('document.querySelector("#editor").value==="Hello, Anchor!"')
            observe(name)
        def select(a,b):
            page.eval_on_selector('#editor',f'e=>e.setSelectionRange({a},{b})')
        def selection():
            return page.eval_on_selector('#editor','e=>[e.selectionStart,e.selectionEnd]')
        try:
            page.goto('http://127.0.0.1:%d/'%server.server_port)
            ready('document.querySelector("#editor").value==="Hello, Anchor!"')
            page.fill('#editor','a📝 a')
            select(1,3)
            click('copy')
            assert server.machine.logical_state()['virtual_clipboard']=='📝'
            click('cut')
            assert page.input_value('#editor')=='a a'
            select(1,1)
            click('paste')
            click('undo')
            click('redo')
            for k in ['Control+z','Control+Shift+z']:
                page.focus('#editor')
                page.keyboard.press(k)
                observe(k)
            click('selectall')
            assert selection()==[0,5]
            page.fill('#query','a')
            page.fill('#replacement','é')
            click('find')
            assert selection()==[0,1]
            click('replace')
            click('replaceall')
            assert page.input_value('#editor')=='é📝 é'
            path='/virtual/notes.txt'
            click('saveas',path)
            page.fill('#editor','new📝')
            click('saveas',path,False)
            assert server.machine.files[path]=='é📝 é'.encode()
            assert 'REJECTED_BY_GATE' in page.inner_text('#trace')
            click('saveas',path,True)
            assert server.machine.files[path]=='new📝'.encode()
            click('save')
            click('packet')
            ready('document.querySelector("#packetview").value.includes("gate_families")')
            assert page.input_value('#packetview')==server.machine.reasoning_prompt()
            with page.expect_download() as info:click('download')
            assert info.value.suggested_filename=='notes.txt'
            assert info.value.path().read_bytes()==server.machine.files[path]
            click('new')
            def upload(name):
                with page.expect_file_chooser() as picker:page.click('#open')
                with page.expect_response('**/api/command') as result:
                    picker.value.set_files({'name':name,'mimeType':'text/plain','buffer':'real é'.encode()})
                assert result.value.ok
                ready('!busy')
                observe('open '+name)
            upload('data.txt')
            assert page.input_value('#editor')=='real é'
            def stale(route):
                response=route.fetch()
                with server.lock:server.machine.send('edit','intervening draft')
                route.fulfill(response=response)
            page.route('**/api/seed-file',stale)
            upload('stale.txt')
            assert page.input_value('#editor')=='intervening draft'
            assert 'REJECTED_BY_GATE' in page.inner_text('#trace')
            click('new',False)
            click('reset',False)
            click('reset',True)
            assert page.input_value('#editor')=='Hello, Anchor!' and not server.machine.files
            return outcomes
        finally:
            page.close()
            server.shutdown()
            worker.join()
if __name__=='__main__':
    if not __debug__: raise RuntimeError('enable assertions')
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,executable_path=shutil.which('chromium'))
        print('Chromium',b.version)
        a,c=[run(b,m) for m in (logical_shell,browser_host)]
        for x,y in zip(a,c,strict=True):assert x==y,(x,y)
        print(len(a),'matching checkpoints')
        b.close()
