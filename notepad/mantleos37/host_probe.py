"""Read-only capability probe for actual Notepad guard in a disposable Heart NEST."""
import argparse
import json
from notepad_guard import WhiteHoleCommandGuard, CommandRejected
from notepad_document import NeutralDocument
from notepad_input import BlackHoleEditorInput
from mantleos37.route_adapter import route_action, replacement_allowed


def main():
    parser=argparse.ArgumentParser(description='Notepad native Anchor 2.0 probe; no document or host file writes')
    parser.add_argument('--verify-native-route', action='store_true')
    args=parser.parse_args()
    if not args.verify_native_route:
        parser.print_help();return 0
    doc=NeutralDocument();guard=WhiteHoleCommandGuard()
    guard.execute(BlackHoleEditorInput.receive('edit','Anchor 2.0'),doc)
    try:
        guard.execute(BlackHoleEditorInput.receive('unsupported',None),doc)
    except CommandRejected:
        refused=True
    else:refused=False
    assert doc.snapshot().text=='Anchor 2.0' and refused
    assert not replacement_allowed('new',True,False)
    assert replacement_allowed('open',True,True)
    print(json.dumps({'result':'NOTEPAD_NATIVE_ROUTE_PASS','authority':'NONE','text':doc.snapshot().text,'unsupported_rejected':refused}))
    return 0

if __name__=='__main__':raise SystemExit(main())
