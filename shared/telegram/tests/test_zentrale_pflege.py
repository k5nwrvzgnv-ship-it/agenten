import asyncio
import unittest
from unittest import mock

import zentrale


class PflegeStartTest(unittest.TestCase):
    def starten(self, code, err=b""):
        proc = mock.Mock(returncode=code, communicate=mock.AsyncMock(return_value=(b"", err)))
        with mock.patch.object(zentrale.asyncio, "create_subprocess_exec", mock.AsyncMock(return_value=proc)) as start, \
                mock.patch.object(zentrale.logger, "warning") as warnung:
            asyncio.run(zentrale.pflegen(None))
        return start.call_args.args, warnung

    def test_eigene_unit_mit_grenze(self):
        befehl, warnung = self.starten(0)
        self.assertEqual(befehl[0], "systemd-run")
        self.assertIn("--unit=pflege", befehl)
        self.assertIn("MemoryMax=1500M", befehl)
        self.assertTrue(befehl[-1].endswith("shared/pflege/pflege.py"))
        warnung.assert_not_called()

    def test_laeuft_noch_ist_nur_eine_zeile(self):
        _, warnung = self.starten(1, b"Unit pflege.service was already loaded")
        warnung.assert_called_once()


if __name__ == "__main__":
    unittest.main()
