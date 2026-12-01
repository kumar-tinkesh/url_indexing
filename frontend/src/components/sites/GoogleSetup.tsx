import { ExternalLink } from "lucide-react";

import VerifyCard from "@/components/sites/VerifyCard";
import CopyField from "@/components/ui/CopyField";
import type { Site } from "@/lib/types";

export default function GoogleSetup({ site, onVerify }: { site: Site; onVerify: () => Promise<void> }) {
  return (
    <VerifyCard
      title="Google Search Console"
      subtitle="Allows us to send your URLs to the Google Indexing API."
      badge="Google"
      verified={site.google_verified}
      verifiedAt={site.google_verified_at}
      checkedAt={site.google_checked_at}
      error={site.google_error}
      onVerify={onVerify}
    >
      {site.google_sa_email ? (
        <>
          <ol className="list-decimal space-y-2 pl-5 text-slate-700">
            <li>
              Open{" "}
              <a
                href="https://search.google.com/search-console"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline"
              >
                Google Search Console
                <ExternalLink className="h-3 w-3" />
              </a>{" "}
              and select the property for <strong className="font-semibold text-slate-900">{site.domain}</strong>.
            </li>
            <li>
              Go to <strong className="font-semibold text-slate-900">Settings → Users and permissions → Add user</strong>.
            </li>
            <li>
              Paste this service-account email and set permission to{" "}
              <strong className="font-semibold text-slate-900">Owner</strong>:
            </li>
          </ol>
          <CopyField value={site.google_sa_email} label="Service account email" />
          <p className="text-xs text-slate-500">
            Then click Verify now. Google can take up to a minute to apply the permission change.
          </p>
          {site.google_verified && site.google_property && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2 text-xs text-emerald-900">
              Matched property: <code className="font-mono font-semibold">{site.google_property}</code>
            </div>
          )}
        </>
      ) : (
        <p className="text-slate-600">
          Google submission is not configured on this server yet. You can still set up IndexNow below.
        </p>
      )}
    </VerifyCard>
  );
}
