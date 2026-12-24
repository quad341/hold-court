import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('consumer', Path(__file__).with_name('consumer.py'))
consumer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(consumer)


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = {key:str(self.root / key) for key in ['spool','rulings','feed','city_root']}
        self.config.update(repos=['owner/repo'], target='mayor', issue_prefix='town', bd='bd', gc='gc', gh='gh')
        self.request = dict(id='a'*64, hold_id='test-hold', repo='owner/repo', pr=42,
                            head_sha='b'*40, action='discuss', note='Why is this held?',
                            ruled_by='operator', ruled_at='2026-09-05T12:00:00Z')
        Path(self.config['rulings']).mkdir()
        self.ruling = Path(self.config['rulings']) / 'test-hold.json'
        consumer.atomic(self.ruling, self.request)
        self.calls = []
        self.exists = False
        self.head = self.request['head_sha']
        self.bead = dict(status='open', updated_at='2026-09-05T12:01:00Z', metadata={})
        self.comments = []
        self.child = None
        self.child_comments = []
        self.ambiguous = None       # what bd lists when the exact id is gone and two or more beads match it
        self.after_read = None      # called once, right after bd has answered the next show or comments
        self.comments_error = None

    def fake_run(self, config, args, body=None):
        self.calls.append((args, body))
        if args[0] == 'gh': return {'state':'OPEN','headRefOid':self.head}
        if args[:2] in (['bd','show'], ['bd','comments']): return self.fake_read(args)
        if args[:2] == ['bd','create']:
            self.exists = True
            return {'id':'created'}
        return {}

    def fake_read(self, args):
        # bd 1.4.0 `show <id>` and `comments <id>` prefer the exact id. For a deleted bead that still has a
        # hierarchical child they exit 0 and answer with the CHILD (reproduced on a throwaway store). With two
        # or more descendants left they exit 1, "ambiguous issue ID" (hc-nqbgt, reproduced the same way).
        bead_id = args[2]
        orphaned = self.child is not None and not self.exists
        if self.ambiguous and not self.exists: raise self.ambiguous_error(args, bead_id)
        # bd stamps every comment with the id of the bead it hangs on
        comments = self.child_comments if orphaned else [dict(c, issue_id=bead_id) for c in self.comments]
        if args[1] == 'comments':
            if self.comments_error: raise self.comments_error
            answer = comments
        else:
            if orphaned: shown = dict(self.child)
            elif not self.exists: raise subprocess.CalledProcessError(1,args)
            else: shown = dict(self.bead, id=bead_id)
            # `show --include-comments` carries the comments in the same answer; without it, only their count
            if '--include-comments' in args: shown['comments'] = comments
            elif comments: shown.update(comment_count=len(comments), comments_omitted=True)
            answer = [shown]
        if self.after_read:
            then, self.after_read = self.after_read, None
            then()
        return answer

    def ambiguous_error(self, args, bead_id):
        # As the real bd prints it: `show` says it on stderr, with the same --json object as a miss;
        # `comments` says it in the --json object and leaves stderr empty.
        said = (f'ambiguous issue ID: "{bead_id}" matches {len(self.ambiguous)} issues: '
                f'[{" ".join(self.ambiguous)}]\nUse more characters to disambiguate')
        if args[1] == 'show':
            output, stderr = self.not_found(bead_id).output, f'Error fetching {bead_id}: {said}\n'
        else:
            output, stderr = json.dumps({'error': f'resolving {bead_id}: {said}', 'schema_version': 1}), ''
        return subprocess.CalledProcessError(1, args, output=output, stderr=stderr)

    def path(self):
        return Path(self.config['spool']) / (self.request['id']+'.json')

    def result(self):
        return consumer.read(Path(self.config['rulings']) / 'test-hold.result.json')

    def test_legacy_and_wrong_repository_rejected(self):
        for request in [dict(self.request,id=''),dict(self.request,repo='wrong/repo')]:
            with self.assertRaises(ValueError): consumer.enqueue(self.config,request)
        self.assertEqual(self.calls,[])

    def test_enqueue_retry_and_acknowledged_reply(self):
        consumer.enqueue(self.config,self.request)
        consumer.enqueue(self.config,self.request)
        self.assertEqual(len(list(Path(self.config['spool']).glob('*.json'))),1)
        self.assertEqual(self.result()['status'],'queued')
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.bead.update(status='in_progress',assignee='mayor')
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.result()['status'],'in_progress')
        self.comments=[{'id':1,'text':'Here is the answer','author':'mayor','created_at':'2026-09-05T12:02:00Z'}]
        self.bead.update(status='closed',metadata={'holdcourt.outcome':'reply_ready'})
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.result()['status'],'reply_ready')
        self.assertEqual(self.result()['thread'][0]['body'],'Here is the answer')
        self.assertEqual(sum(args[:2]==['gc','sling'] for args,_ in self.calls),1)
        self.assertEqual(sum(args[:2]==['bd','create'] for args,_ in self.calls),1)
        description=next(body for args,body in self.calls if args[:2]==['bd','create'])
        self.assertIn('analysis only',description)
        self.assertIn(self.request['head_sha'],description)

    def test_unclear_close_returns_clarification_and_preserves_intent(self):
        self.request.update(action='close', note='Close if this is superseded; clarify which replacement first.')
        consumer.atomic(self.ruling, self.request)
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        create = next((args, body) for args, body in self.calls if args[:2] == ['bd', 'create'])
        self.assertEqual(create[0][create[0].index('--id')+1], 'town-hc-' + self.request['id'][:24])
        self.assertIn('Deliver text verbatim only when the operator explicitly asks', create[1])
        self.assertIn('pause execution and return to discussion', create[1])
        self.comments = [{'id':1, 'text':'What is the reason to close?', 'author':'mayor', 'created_at':'2026-09-05T12:02:00Z'}]
        self.bead.update(metadata={'holdcourt.outcome':'needs_clarification'})
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(self.result()['status'], 'needs_clarification')
        self.assertEqual(self.result()['thread'][0]['body'], 'What is the reason to close?')
        self.assertEqual(consumer.read(self.ruling), self.request)
        self.assertEqual(consumer.read(self.path())['request']['action'], 'close')

    def test_every_new_action_requires_response(self):
        for action in ['proceed', 'changes', 'close', 'discuss']:
            for note in ['', ' \n\t']:
                with self.subTest(action=action, note=note), self.assertRaises(ValueError):
                    consumer.enqueue(self.config, dict(self.request, action=action, note=note))
        self.assertFalse(Path(self.config['spool']).exists())

    def test_previously_queued_blank_request_can_still_be_observed(self):
        legacy = dict(self.request, note='')
        consumer.atomic(self.ruling, legacy)
        consumer.atomic(self.path(), {'request':legacy, 'routed':True, 'bead_id':'town-hc-legacy'})
        self.exists = True
        self.bead.update(metadata={'holdcourt.outcome':'needs_clarification'})
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(self.result()['status'], 'needs_clarification')

    def test_command_exposes_configured_tools_to_child_commands(self):
        config = dict(self.config, bd='/custom/beads/bin/bd', gc='/custom/gc/bin/gc', gh='/usr/bin/gh')
        with patch.dict(os.environ, {'PATH':'/usr/bin:/bin'}), patch('subprocess.run') as run:
            run.return_value.stdout = '{}'
            consumer.command(config, [config['gc'], 'sling', 'mayor', 'test'])
        environment = run.call_args.kwargs['env']
        self.assertEqual(environment['PATH'].split(os.pathsep)[:2], ['/custom/beads/bin', '/custom/gc/bin'])
        self.assertTrue(environment['PATH'].endswith('/usr/bin:/bin'))
        self.assertEqual(environment['GC_CITY_ROOT'], config['city_root'])

    def test_failed_dispatch_exposes_command_diagnostic(self):
        consumer.enqueue(self.config, self.request)
        failure = subprocess.CalledProcessError(1, ['gc', 'sling'], stderr='target unavailable')
        with patch.object(consumer, 'sync_job', side_effect=failure), patch('sys.stderr'):
            consumer.worker(self.config)
        self.assertIn('target unavailable', self.result()['summary'])
        self.assertIn('target unavailable', consumer.read(self.path())['last_error'])

    def test_stale_head_never_dispatches(self):
        consumer.enqueue(self.config,self.request)
        self.head='c'*40
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.result()['status'],'needs_decision')
        self.assertFalse(any(args[0]=='gc' for args,_ in self.calls))

    def test_superseded_unsent_decision_does_not_dispatch(self):
        consumer.enqueue(self.config,self.request)
        consumer.atomic(self.ruling,dict(self.request,id='d'*64))
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.calls,[])

    def test_old_reply_preserved_without_overwriting_new_result(self):
        consumer.enqueue(self.config,self.request)
        consumer.sync_job(self.config,self.path(),self.fake_run)
        newer=dict(self.request,id='d'*64)
        consumer.atomic(self.ruling,newer)
        consumer.enqueue(self.config,newer)
        self.comments=[{'id':1,'text':'Late reply','author':'mayor','created_at':'2026-09-05T12:02:00Z'}]
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.result()['ruling_id'],newer['id'])
        thread=consumer.read(Path(self.config['rulings'])/'test-hold.thread.json')
        self.assertEqual(thread['messages'][0]['body'],'Late reply')

    def test_closed_task_without_outcome_is_not_execution(self):
        consumer.enqueue(self.config,self.request)
        self.bead['status']='closed'
        consumer.sync_job(self.config,self.path(),self.fake_run)
        self.assertEqual(self.result()['status'],'needs_decision')

    # gm-19t2t: the city deletes closed beads older than 30 days. A ruling bead that is gone is archived
    # and finished, never a failed handoff; anything else that stops `bd show` is still a failure.
    def not_found(self, bead_id):
        return subprocess.CalledProcessError(
            1, ['bd', 'show', bead_id, '--json'],
            output='{\n  "error": "no issues found matching the provided IDs",\n  "schema_version": 1\n}\n',
            stderr=f"Issue {bead_id} not found\nHint: this ID may have never existed, or may reference a deleted/purged record\n")

    def finish_then_delete(self, outcome='executed', close_reason='merged as asked'):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.comments = [{'id': 1, 'text': 'Done: merged', 'author': 'mayor', 'created_at': '2026-09-05T12:02:00Z'}]
        self.bead.update(status='closed', close_reason=close_reason, closed_at='2026-09-05T12:03:00Z',
                         metadata={'holdcourt.outcome': outcome})
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(self.result()['status'], outcome)
        bead_id = consumer.read(self.path())['bead_id']
        self.deleted = self.not_found(bead_id)
        return bead_id

    def gone_worker(self):
        original = consumer.sync_job
        with patch.object(consumer, 'sync_job', lambda config, path: original(config, path, self.gone_run)), \
                patch('sys.stderr'):
            consumer.worker(self.config)

    def gone_run(self, config, args, body=None):
        if args[:2] in (['bd', 'show'], ['bd', 'comments']) and getattr(self, 'deleted', None) is not None:
            self.calls.append((args, body))
            raise self.deleted
        return self.fake_run(config, args, body)

    def test_deleted_finished_ruling_is_archived_and_keeps_its_result(self):
        bead_id = self.finish_then_delete()
        before = self.result()
        self.gone_worker()
        job = consumer.read(self.path())
        self.assertIn('archived', job)
        self.assertIn(bead_id, job['archived']['reason'])
        self.assertNotIn('last_error', job)
        self.assertEqual(self.result(), before)
        self.assertEqual(self.result()['status'], 'executed')

    def test_archived_job_is_not_polled_again(self):
        self.finish_then_delete()
        self.gone_worker()
        polled = len(self.calls)
        self.gone_worker()
        self.gone_worker()
        self.assertEqual(len(self.calls), polled)

    def test_deleted_ruling_never_seen_finished_needs_a_decision(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(self.result()['status'], 'queued')
        bead_id = consumer.read(self.path())['bead_id']
        self.deleted = self.not_found(bead_id)
        self.gone_worker()
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'needs_decision')
        self.assertIn(bead_id, self.result()['summary'])

    def test_store_outage_is_still_a_failure_not_an_archive(self):
        bead_id = self.finish_then_delete()
        self.deleted = subprocess.CalledProcessError(1, ['bd', 'show', bead_id, '--json'], output='',
                                                     stderr='Error: dolt server unreachable: connection refused')
        self.gone_worker()
        job = consumer.read(self.path())
        self.assertNotIn('archived', job)
        self.assertIn('connection refused', job['last_error'])
        self.assertEqual(self.result()['status'], 'failed')

    def test_not_found_for_another_id_is_not_this_ruling_missing(self):
        bead_id = self.finish_then_delete()
        self.deleted = self.not_found('town-hc-' + 'f' * 24)
        self.deleted.output = ''
        self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'failed')
        self.assertNotEqual(bead_id, 'town-hc-' + 'f' * 24)
        # the --json answer alone, for a show of another id, is not this bead missing either
        self.deleted = self.not_found('town-hc-' + 'f' * 24)
        self.deleted.stderr = ''
        self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'failed')

    # hc-akyov review round 1. bd 1.4.0 prints the same --json error object for a lookup that FAILS
    # as for a bead that does not exist; only the stderr line tells them apart (reproduced with the real
    # bd on a throwaway store: labels table renamed away, an open ruling was archived for good).
    def failed_lookup(self, bead_id):
        error = self.not_found(bead_id)
        error.stderr = f"Error fetching {bead_id}: get issue labels: get labels: Error 1146: table not found: labels\n"
        return error

    def test_failed_lookup_is_not_a_missing_bead(self):
        bead_id = self.finish_then_delete()
        self.deleted = self.failed_lookup(bead_id)
        self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'failed')

    def test_failed_lookup_of_a_live_ruling_recovers_on_the_next_pass(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.deleted = self.failed_lookup(consumer.read(self.path())['bead_id'])
        self.gone_worker()
        self.assertEqual(self.result()['status'], 'failed')
        self.deleted = None
        self.bead.update(status='in_progress', assignee='mayor')
        self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'in_progress')

    def test_a_publish_that_fails_leaves_the_job_unarchived_to_retry(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.deleted = self.not_found(consumer.read(self.path())['bead_id'])
        original = consumer.publish
        def failing(config, request, status, summary, thread=None):
            if status == 'needs_decision':
                raise OSError('disk full')
            return original(config, request, status, summary, thread)
        with patch.object(consumer, 'publish', failing):
            self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.gone_worker()
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'needs_decision')

    def test_a_finished_ruling_whose_last_pass_failed_gets_its_result_back(self):
        bead_id = self.finish_then_delete()
        self.deleted = subprocess.CalledProcessError(1, ['bd', 'show', bead_id, '--json'], output='',
                                                     stderr='Error: dolt server unreachable: connection refused')
        self.gone_worker()
        self.assertEqual(self.result()['status'], 'failed')
        self.deleted = self.not_found(bead_id)
        self.gone_worker()
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'executed')

    def test_the_archive_protocol_the_city_reads_is_declared(self):
        # gc-management's hq-retention retires its Hold Court keep class only on ARCHIVE_PROTOCOL >= 2
        self.assertGreaterEqual(consumer.ARCHIVE_PROTOCOL, 2)

    def test_command_never_hands_bd_a_store_selector_from_the_caller(self):
        selectors = {'BEADS_DIR': '/rig/.beads', 'BEADS_DB': '/rig/x.db', 'BD_DB': '/rig/y.db',
                     'BEADS_DOLT_SERVER_PORT': '3307', 'BEADS_DOLT_SERVER_DATABASE': 'rig'}
        with patch.dict(os.environ, dict(selectors, PATH='/usr/bin:/bin')), patch('subprocess.run') as run:
            run.return_value.stdout = '{}'
            consumer.command(self.config, ['bd', 'show', 'town-hc-x', '--json'])
        environment = run.call_args.kwargs['env']
        self.assertEqual(sorted(k for k in environment if k in selectors), [])
        self.assertEqual(environment['GC_CITY_ROOT'], self.config['city_root'])

    def test_deleted_bead_of_an_unrouted_job_is_created_as_before(self):
        consumer.enqueue(self.config, self.request)
        self.deleted = None
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(sum(args[:2] == ['bd', 'create'] for args, _ in self.calls), 1)
        self.assertNotIn('archived', consumer.read(self.path()))

    # hc-hzv8j item 1: a job synced before last_status existed says how its ruling ended only through the
    # close entry in its thread.
    def forget_last_status(self):
        job = consumer.read(self.path())
        del job['last_status']
        consumer.atomic(self.path(), job)

    def test_legacy_job_with_a_close_entry_keeps_its_result(self):
        self.finish_then_delete()
        self.forget_last_status()
        before = self.result()
        self.gone_worker()
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result(), before)

    def test_legacy_job_whose_result_was_lost_to_a_failed_pass_needs_a_decision(self):
        bead_id = self.finish_then_delete()
        self.forget_last_status()
        self.deleted = subprocess.CalledProcessError(1, ['bd', 'show', bead_id, '--json'], output='',
                                                     stderr='Error: dolt server unreachable: connection refused')
        self.gone_worker()
        self.assertEqual(self.result()['status'], 'failed')
        self.deleted = self.not_found(bead_id)
        self.gone_worker()
        job = consumer.read(self.path())
        self.assertEqual(self.result()['status'], 'needs_decision')
        self.assertIn(bead_id, self.result()['summary'])
        self.assertIn('archived', job)
        self.assertNotIn('last_error', job)

    def test_legacy_job_closed_without_a_reason_needs_a_decision(self):
        # No close_reason means no close entry, so nothing in the job says the ruling ended: do not claim it did.
        bead_id = self.finish_then_delete(close_reason=None)
        self.forget_last_status()
        self.gone_worker()
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'needs_decision')
        self.assertIn(bead_id, self.result()['summary'])

    # hc-hzv8j item 2: a show answer with another id is not this ruling.
    def leave_only_a_child(self, bead_id):
        self.exists = False
        self.child = dict(id=bead_id + '.1', status='closed', assignee='polecat', updated_at='2026-09-05T13:00:00Z',
                          closed_at='2026-09-05T13:00:00Z', close_reason='CHILD-CLOSE', notes='CHILD-NOTES',
                          metadata={'holdcourt.outcome': 'executed'})
        self.child_comments = [{'id': 9, 'issue_id': bead_id + '.1', 'text': 'CHILD-COMMENT', 'author': 'polecat',
                                'created_at': '2026-09-05T13:00:00Z'}]

    def assert_nothing_of_the_child(self):
        rulings = Path(self.config['rulings'])
        for path in [self.path(), rulings / 'test-hold.result.json', rulings / 'test-hold.thread.json']:
            text = path.read_text()
            for word in ['CHILD-COMMENT', 'CHILD-NOTES', 'CHILD-CLOSE']:
                self.assertNotIn(word, text, f'{path.name} carries the child bead\'s {word}')

    def test_child_of_a_deleted_open_ruling_is_not_synced_as_the_ruling(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        before = consumer.read(self.path())
        self.leave_only_a_child(before['bead_id'])
        self.gone_worker()
        self.gone_worker()
        job = consumer.read(self.path())
        self.assert_nothing_of_the_child()
        self.assertNotEqual(self.result()['status'], 'executed')
        self.assertEqual(job['last_status'], before['last_status'])
        self.assertEqual(job['last_synced'], before['last_synced'])

    def test_child_of_a_deleted_finished_ruling_is_not_synced_over_its_outcome(self):
        bead_id = self.finish_then_delete(outcome='needs_clarification')
        before = consumer.read(self.path())
        self.deleted = None  # bd does not say 'not found' here: it answers with the child
        self.leave_only_a_child(bead_id)
        self.gone_worker()
        self.gone_worker()
        job = consumer.read(self.path())
        self.assert_nothing_of_the_child()
        self.assertNotEqual(self.result()['status'], 'executed')
        self.assertEqual(job['last_status'], 'needs_clarification')
        self.assertEqual(job['thread'], before['thread'])

    def test_child_does_not_stand_in_for_a_ruling_that_was_never_routed(self):
        consumer.enqueue(self.config, self.request)
        bead_id = 'town-hc-' + self.request['id'][:24]
        self.leave_only_a_child(bead_id)
        self.gone_worker()
        self.gone_worker()
        self.assert_nothing_of_the_child()
        made = [n for n, (args, _) in enumerate(self.calls)
                if args[:2] == ['bd', 'create'] and args[args.index('--id') + 1] == bead_id]
        slung = [n for n, (args, _) in enumerate(self.calls) if args[:2] == ['gc', 'sling']]
        self.assertEqual((len(made), len(slung)), (1, 1), 'the ruling bead must be created, then slung')
        self.assertLess(made[0], slung[0])
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'queued')

    def test_a_child_answer_archives_the_ruling_and_keeps_its_finished_result(self):
        # bd answers with a child only when the exact id is gone, so this is the not-found case.
        bead_id = self.finish_then_delete()
        before = self.result()
        self.deleted = None
        self.leave_only_a_child(bead_id)
        self.gone_worker()
        job = consumer.read(self.path())
        self.assertIn('archived', job)
        self.assertNotIn('last_error', job)
        self.assertEqual(self.result(), before)
        self.assert_nothing_of_the_child()

    def test_an_answer_about_a_bead_that_is_no_child_is_neither_synced_nor_archived(self):
        # Only a child says the ruling bead is gone. An answer about any other bead, or one with no id, is
        # retried: never synced, and never archived, because archiving is for good.
        bead_id = self.finish_then_delete()
        before = consumer.read(self.path())
        self.deleted = None
        self.leave_only_a_child(bead_id)
        for other in [bead_id.replace('town-', 'else-', 1), bead_id + '0', None]:
            with self.subTest(answered=other):
                self.child['id'] = other
                self.gone_worker()
                job = consumer.read(self.path())
                self.assert_nothing_of_the_child()
                self.assertNotIn('archived', job)
                self.assertEqual(job['thread'], before['thread'])
                self.assertIn(f'answered with another bead: {other}', job['last_error'])
                self.assertEqual(self.result()['status'], 'failed')

    def test_a_create_that_landed_without_an_answer_is_slung_and_not_repeated(self):
        # command() gives bd 90 s, so a create can time out after the bead exists, and bd refuses a second
        # create under the same id: the retry must see the ruling under its own id and only sling it.
        consumer.enqueue(self.config, self.request)

        def lose_the_create_answer(config, args, body=None):
            answer = self.fake_run(config, args, body)
            if args[:2] == ['bd', 'create']:
                raise subprocess.TimeoutExpired(args, 90)
            return answer

        with self.assertRaises(subprocess.TimeoutExpired):
            consumer.sync_job(self.config, self.path(), lose_the_create_answer)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        self.assertEqual(sum(args[:2] == ['bd', 'create'] for args, _ in self.calls), 1)
        self.assertEqual(sum(args[:2] == ['gc', 'sling'] for args, _ in self.calls), 1)
        self.assertTrue(consumer.read(self.path())['routed'])
        self.assertEqual(self.result()['status'], 'queued')

    # hc-nqbgt: a deleted ruling that left two or more descendants.
    def leave_several(self, bead_id, *suffixes):
        self.exists = False
        self.child = None
        self.ambiguous = [bead_id + suffix for suffix in suffixes]

    def test_finished_ruling_deleted_leaving_two_children_is_never_overwritten(self):
        bead_id = self.finish_then_delete()
        before, job = self.result(), consumer.read(self.path())
        self.deleted = None  # bd does not say 'not found' here: it says the id is ambiguous
        self.leave_several(bead_id, '.1', '.2')
        for attempt in (1, 2, 3):
            self.gone_worker()
            self.assertEqual(self.result(), before, f'pass {attempt} overwrote the finished result')
        self.assertEqual(consumer.read(self.path())['thread'], job['thread'])

    def test_open_ruling_deleted_leaving_descendants_is_archived_and_needs_a_decision(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        bead_id = consumer.read(self.path())['bead_id']
        self.leave_several(bead_id, '.1', '.1.1')  # a child and a grandchild: bd lists both
        self.gone_worker()
        self.gone_worker()
        job = consumer.read(self.path())
        self.assertIn('archived', job, 'the worker is still polling a bead that is gone')
        self.assertNotIn('last_error', job)
        self.assertEqual(self.result()['status'], 'needs_decision')
        self.assertIn(bead_id, self.result()['summary'])

    def test_ambiguity_naming_more_than_the_rulings_descendants_archives_nothing(self):
        # Archiving is for good, and only the ruling's own descendants say it is gone (as for a `show` answer):
        # a list that names the ruling itself, or any other bead, does not.
        bead_id = self.finish_then_delete()
        before = consumer.read(self.path())
        self.deleted = None
        for suffixes in (('', '.1'), ('0', '1'), ('.1', '0')):
            with self.subTest(listed=suffixes):
                self.leave_several(bead_id, *suffixes)
                self.gone_worker()
                job = consumer.read(self.path())
                self.assertNotIn('archived', job)
                self.assertEqual(job['thread'], before['thread'])

    def test_ambiguous_id_does_not_stand_in_for_a_ruling_that_was_never_routed(self):
        consumer.enqueue(self.config, self.request)
        bead_id = 'town-hc-' + self.request['id'][:24]
        self.leave_several(bead_id, '.1', '.2')
        self.gone_worker()
        self.gone_worker()
        made = [n for n, (args, _) in enumerate(self.calls)
                if args[:2] == ['bd', 'create'] and args[args.index('--id') + 1] == bead_id]
        slung = [n for n, (args, _) in enumerate(self.calls) if args[:2] == ['gc', 'sling']]
        self.assertEqual((len(made), len(slung)), (1, 1), 'the ruling bead must be created, then slung')
        self.assertLess(made[0], slung[0])
        self.assertNotIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'queued')

    # A pass reads bd more than once: the ruling can be deleted after the first answer, and a later read then
    # gets whatever is left under the same id.
    def test_childs_comments_are_not_synced_when_a_finished_ruling_is_deleted_mid_pass(self):
        bead_id = self.finish_then_delete()
        before = self.result()
        self.deleted = None
        self.after_read = lambda: self.leave_only_a_child(bead_id)
        for _ in range(3):
            self.gone_worker()
            self.assert_nothing_of_the_child()
        self.assertIsNone(self.after_read, 'the ruling was never deleted mid-pass')
        self.assertEqual(self.result(), before)

    def test_childs_comments_are_not_synced_when_an_open_ruling_is_deleted_mid_pass(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        bead_id = consumer.read(self.path())['bead_id']
        self.after_read = lambda: self.leave_only_a_child(bead_id)
        for _ in range(3):
            self.gone_worker()
            self.assert_nothing_of_the_child()
        self.assertIsNone(self.after_read, 'the ruling was never deleted mid-pass')
        self.assertIn('archived', consumer.read(self.path()))
        self.assertEqual(self.result()['status'], 'needs_decision')

    def test_finished_ruling_deleted_mid_pass_leaving_two_children_keeps_its_result(self):
        bead_id = self.finish_then_delete()
        before = self.result()
        self.deleted = None
        self.after_read = lambda: self.leave_several(bead_id, '.1', '.2')
        for _ in range(3):
            self.gone_worker()
        self.assertIsNone(self.after_read, 'the ruling was never deleted mid-pass')
        self.assertEqual(self.result(), before)

    def test_failed_comments_read_of_a_live_ruling_is_retried_not_archived(self):
        consumer.enqueue(self.config, self.request)
        consumer.sync_job(self.config, self.path(), self.fake_run)
        bead_id = consumer.read(self.path())['bead_id']
        # a `comments` failure says why in the --json object only; stderr is empty
        self.comments_error = subprocess.CalledProcessError(
            1, ['bd', 'comments', bead_id, '--json'], stderr='',
            output=json.dumps({'error': 'getting comments: dolt server unreachable', 'schema_version': 1}))
        self.gone_worker()
        self.assertNotIn('archived', consumer.read(self.path()))
        self.comments_error = None
        self.bead.update(status='in_progress', assignee='mayor')
        self.gone_worker()
        self.assertEqual(self.result()['status'], 'in_progress')


if __name__ == '__main__': unittest.main()
