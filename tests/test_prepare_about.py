# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_about import load_about_plan, PATCH
from prepare_overlay import Refused


class AboutOverlayTests(unittest.TestCase):
    def test_real_four_patch_plan_exact_paths(self):
        plan,assets=load_about_plan()
        self.assertEqual((len(plan.patches),len(plan.files),len(assets)),(4,14,2))
        targets={x.path for x in plan.files}
        self.assertNotIn("browser/base/content/aboutDialog-appUpdater.js",targets)
        self.assertNotIn("toolkit/mozapps/update/UpdateService.sys.mjs",targets)
        self.assertNotIn("browser/components/newtab/metrics.yaml",targets)
        self.assertIn("browser/base/content/aboutDialog.xhtml",targets)

    def test_tampered_about_and_stage3_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            shutil.copytree(ROOT/"native",root/"native")
            shutil.copytree(ROOT/"design/wallpapers",root/"design/wallpapers")
            shutil.copyfile(ROOT/"upstream-lock.json",root/"upstream-lock.json")
            path=root/PATCH;path.write_bytes(path.read_bytes()+b"\n")
            with self.assertRaisesRegex(Refused,"About patch digest mismatch"):load_about_plan(root)

    def test_native_about_added_xml_block_is_well_formed_and_link_only(self):
        patch=(ROOT/PATCH).read_text()
        lines=patch.splitlines()
        start=next(i for i,line in enumerate(lines) if line.startswith('+          <vbox id="yume-dev-support"'))
        end=next(i for i in range(start+1,len(lines)) if lines[i]=="+          </vbox>")
        xml="\n".join(x[1:] for x in lines[start:end+1])
        panel=ET.fromstring(xml)
        self.assertEqual(panel.attrib["hidden"],"true")
        self.assertIsNotNone(panel.find('description[@data-l10n-id="yume-dev-independence"]'))
        hrefs=[x.attrib["href"] for x in panel.iter() if "href" in x.attrib]
        self.assertEqual(len(hrefs),5)
        self.assertEqual(hrefs.count("https://sh1kami.github.io/Yume-Browser/"),1)
        self.assertEqual(sum(x.startswith("https://github.com/Sh1kami/Yume-Browser") for x in hrefs),4)
        self.assertNotIn("update-checkForUpdatesButton",xml)
        self.assertNotIn("body=",xml)
        self.assertNotIn("token=",xml)
        self.assertFalse(any(x.tag in ("script","form","iframe") for x in panel.iter()))

    def test_apply_confirmation_required(self):
        r=subprocess.run([sys.executable,str(ROOT/"tools/prepare_about.py"),"apply","--checkout",str(ROOT)],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        self.assertIn("--confirm-source-dev-only",r.stderr)


if __name__=="__main__":unittest.main()
