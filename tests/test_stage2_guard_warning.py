import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / 'packages/update-aura'
WARNING = PACKAGE / 'stage2-guard-warning'


class GuardWarning(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.log = self.root / 'log'
        self.log.touch()
        (self.root / 'bin').mkdir()
        self.fake('wall', 'read -r title; echo "wall $title" >> "$LOG"')
        self.fake('notify-send', 'echo "notify $DBUS_SESSION_BUS_ADDRESS $*" >> "$LOG"')
        self.fake('setpriv', 'echo "$1 $2 $3" >> "$LOG"; shift 3; exec "$@"')
        # The wait ends when both messages are out, as two minutes are enough for them,
        # or with the test's folder, so that a failed test leaves nothing running.
        self.fake('sleep', '''echo "wait $1" >> "$LOG"
            while [ -e "$LOG" ] && ! { grep -q '^wall' "$LOG" && grep -q '^notify' "$LOG"; }; do :; done''')
        self.bus = self.root / 'user/1000/bus'
        self.bus.parent.mkdir(parents=True)
        listener = socket.socket(socket.AF_UNIX)
        self.addCleanup(listener.close)
        listener.bind(str(self.bus))

    def fake(self, name, body):
        path = self.root / 'bin' / name
        path.write_text(f'#!/bin/sh\n{body}\n')
        path.chmod(0o755)

    def warn(self, state):
        # As systemctl is-active answers: 0 only for "active".
        self.fake('systemctl', f'[ "$*" = "is-active --quiet aurora-stage2-commit.service" ] && [ {state} = active ]')
        env = dict(os.environ, PATH=f'{self.root}/bin:{os.environ["PATH"]}', LOG=str(self.log),
                   AURORA_RUN_USER=str(self.root / 'user'))
        subprocess.run([WARNING], env=env, check=True, stdout=subprocess.DEVNULL, timeout=60)
        return self.log.read_text()

    def test_an_uncommitted_trial_warns_the_desktop_and_the_terminals(self):
        # "activating": the commit still waits for a device that never binds.
        for state in ('failed', 'activating', 'inactive'):
            with self.subTest(state):
                self.log.write_text('')
                log = self.warn(state)
                self.assertIn('wall This Mac is about to restart\n', log)
                self.assertIn(f'--reuid={os.getuid()} --regid={os.getgid()} --init-groups\n', log)
                self.assertIn(f'notify unix:path={self.bus} ', log)
                self.assertRegex(log, r'at \d\d:\d\d this Mac restarts')

    def test_a_committed_trial_warns_nobody_and_does_not_wait(self):
        self.assertEqual(self.warn('active'), '')

    def test_a_desktop_that_hangs_does_not_delay_the_restart(self):
        never = f'{self.log}.never'
        os.mkfifo(never)
        self.addCleanup(os.close, os.open(never, os.O_RDWR))  # Nothing to read until the test is over.
        self.fake('notify-send', 'echo notify >> "$LOG"; read -r _ < "$LOG.never"')
        self.fake('timeout', 'shift; exec "$@"')  # Its limit would hide a script that waits for the desktop.
        self.assertIn('wait 120\n', self.warn('failed'))  # Returns although notify-send never does.

    def test_the_restart_keeps_its_time_and_does_not_depend_on_the_warning(self):
        service = (PACKAGE / 'aurora-stage2-guard.service').read_text()
        self.assertRegex(service, r'(?m)^ExecStartPre=-/usr/libexec/aurora/stage2-guard-warning\n'
                                  r'ExecStart=/usr/libexec/aurora/aurora-stage2-commit --guard$')
        minutes = int(re.search(r'(?m)^OnBootSec=(\d+)min$', (PACKAGE / 'aurora-stage2-guard.timer').read_text())[1])
        wait = int(re.search(r'(?m)^wait=(\d+)$', WARNING.read_text())[1])
        self.assertEqual(minutes * 60 + wait, 12 * 60)


if __name__ == '__main__':
    unittest.main()
