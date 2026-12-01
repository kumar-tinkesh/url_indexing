"use client";

import { Download } from "lucide-react";

import VerifyCard from "@/components/sites/VerifyCard";
import Button from "@/components/ui/Button";
import CopyField from "@/components/ui/CopyField";
import type { Site } from "@/lib/types";

function downloadKeyFile(key: string) {
  const blob = new Blob([key], { type: "text/plain" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${key}.txt`;
  a.click();
  URL.revokeObjectURL(a.href);
}

export default function IndexNowSetup({ site, onVerify }: { site: Site; onVerify: () => Promise<void> }) {
  const key = site.indexnow_key ?? "";
  return (
    <VerifyCard
      title="Bing & Yandex (IndexNow)"
      subtitle="Allows us to notify Bing, Yandex, and other IndexNow-enabled search engines."
      badge="IndexNow"
      verified={site.indexnow_verified}
      verifiedAt={site.indexnow_verified_at}
      checkedAt={site.indexnow_checked_at}
      error={site.indexnow_error}
      onVerify={onVerify}
    >
      <ol className="list-decimal space-y-2 pl-5 text-slate-700">
        <li>Download your IndexNow key file:</li>
      </ol>
      <div>
        <Button type="button" variant="secondary" onClick={() => downloadKeyFile(key)}>
          <Download className="h-4 w-4 text-indigo-600" />
          Download {key}.txt
        </Button>
      </div>
      <ol start={2} className="list-decimal space-y-2 pl-5 text-slate-700">
        <li>
          Upload it to the <strong className="font-semibold text-slate-900">root directory</strong> of
          your website (same folder as <code className="font-mono text-xs">robots.txt</code>), keeping
          the exact filename.
        </li>
        <li>Verify this URL loads publicly and displays only the key:</li>
      </ol>
      {site.indexnow_key_url && <CopyField value={site.indexnow_key_url} label="Key URL" />}
      <p className="text-xs text-slate-500">Then click Verify now.</p>
    </VerifyCard>
  );
}
