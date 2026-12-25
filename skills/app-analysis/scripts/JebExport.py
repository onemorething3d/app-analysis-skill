# -*- coding: utf-8 -*-
# Export the open JEB project's Java code to a folder. Run it with the MCP tool jeb run_script:
#   script_path_or_content = this file, script_arguments = [OUTDIR, SIGNATURE_REGEX or "", TOTAL_TIMEOUT_SECONDS]
# Signature example: Lcom/abc/.*   Result summary: OUTDIR/_export.txt
import codecs
import os
import sys
import time
from java.util.regex import Pattern
from com.pnfsoftware.jeb.client.api import IScript
from com.pnfsoftware.jeb.core import RuntimeProjectUtil
from com.pnfsoftware.jeb.core.units.code.android import IDexUnit
from com.pnfsoftware.jeb.core.util import DecompilerHelper
from com.pnfsoftware.jeb.util.io import IO


class JebExport(IScript):
    def run(self, ctx):
        a = [x for x in sys.argv if not x.endswith('.py')]
        if not a:
            print('no arguments: %r' % (sys.argv,))
            return
        out, sig, limit = a[0], (a[1] if len(a) > 1 else ''), int(a[2] if len(a) > 2 and a[2] else 600)
        prj = ctx.getMainProject()
        lines = []
        for dex in RuntimeProjectUtil.findUnitsByType(prj, IDexUnit, False):
            dex.process()
            exp = DecompilerHelper.getDecompiler(dex).getExporter()
            exp.setOutputFolder(IO.createFolder(out))
            exp.setMethodTimeout(60 * 1000)
            exp.setTotalTimeout(limit * 1000)
            if sig:
                exp.setSignaturePattern(Pattern.compile(sig))
            t = time.time()
            ok = exp.export()
            err = exp.getErrors()
            lines.append(u'%s success=%s seconds=%.1f errors=%d' % (dex.getName(), ok, time.time() - t, len(err)))
            for k in err.keySet():
                lines.append(u'  %s : %s' % (k, err.get(k)))
        f = codecs.open(os.path.join(out, '_export.txt'), 'w', 'utf-8')
        f.write(u'\n'.join(lines))
        f.close()
        print(lines[0] if lines else 'no dex unit')
