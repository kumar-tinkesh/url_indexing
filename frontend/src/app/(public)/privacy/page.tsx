import LegalPage from "@/components/ui/LegalPage";

export const metadata = { title: "Privacy Policy · URL Indexing" };

export default function PrivacyPage() {
  return (
    <LegalPage title="Privacy Policy" updated="[date]">
      <p>
        This policy explains what personal data URL Indexing (&quot;we&quot;, [Company name], [address]) collects
        and how it is used. Contact: [privacy email].
      </p>

      <h2>What we collect</h2>
      <ul>
        <li><b>Account:</b> email address, optional name, password (stored only as a secure hash).</li>
        <li><b>Your content:</b> websites you add, URLs you submit, their submission and index status, page audit results, API key names.</li>
        <li><b>Google connection (optional):</b> if you connect Search Console, an encrypted access token and your Google account email.</li>
        <li><b>Technical:</b> IP address for security and rate limiting; server logs.</li>
      </ul>

      <h2>Why we use it</h2>
      <ul>
        <li>To provide the Service: submit URLs, check index status, run page audits, send account emails.</li>
        <li>To keep it secure: prevent abuse, enforce limits, investigate problems.</li>
        <li>We do not sell your data and do not use it for advertising.</li>
      </ul>

      <h2>Services we share data with</h2>
      <p>Only what each one needs to do its job for you:</p>
      <ul>
        <li>Google (Indexing API, Search Console API, Google sign-in): submitted URLs and properties.</li>
        <li>IndexNow (Bing, Yandex and partners): submitted URLs.</li>
        <li>[Serper.dev]: URLs being checked in Google search.</li>
        <li>[Microsoft Azure OpenAI]: page facts for AI page checks (not your account details).</li>
        <li>[Email provider]: your email address to deliver account emails.</li>
        <li>[Hosting provider, error tracking provider].</li>
      </ul>

      <h2>Cookies</h2>
      <p>
        We use one essential cookie to keep you logged in. No advertising or tracking cookies.
      </p>

      <h2>How long we keep it</h2>
      <p>
        While your account exists. When you delete your account, your account data, sites, submissions,
        keys and Google connection are deleted; backups are overwritten within [N] days.
      </p>

      <h2>Your rights</h2>
      <p>
        You can see and change your details in Settings, export submission results as CSV, disconnect
        Google at any time, and delete your account. For other requests (access, correction, objection)
        email [privacy email]. [Add jurisdiction-specific rights, e.g. GDPR / DPDP Act, as applicable.]
      </p>

      <h2>Security</h2>
      <p>
        Passwords are hashed, API keys are stored only as hashes, OAuth tokens are encrypted, and the
        Service is served over HTTPS.
      </p>
    </LegalPage>
  );
}
