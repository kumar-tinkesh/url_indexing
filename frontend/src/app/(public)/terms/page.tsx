import LegalPage from "@/components/ui/LegalPage";

export const metadata = { title: "Terms of Service · URL Indexing" };

export default function TermsPage() {
  return (
    <LegalPage title="Terms of Service" updated="[date]">
      <p>
        These terms apply to your use of URL Indexing (&quot;the Service&quot;), operated by [Company
        name], [address] (&quot;we&quot;). By creating an account you agree to them.
      </p>

      <h2>1. The Service</h2>
      <p>
        The Service lets you notify search engines (Google Indexing API, IndexNow) about URLs on websites
        you own, check their index status, submit sitemaps, and audit pages. Search engines decide on
        their own whether and when to crawl or index a page. <b>We do not guarantee indexing, ranking or
        traffic.</b>
      </p>

      <h2>2. Your account</h2>
      <ul>
        <li>Give accurate information and keep your password and API keys secret.</li>
        <li>You are responsible for everything done with your account and keys.</li>
        <li>One person or organization per account unless we agree otherwise.</li>
      </ul>

      <h2>3. Acceptable use</h2>
      <ul>
        <li>Only submit URLs for websites you own or are authorized to manage.</li>
        <li>No spam, malware, illegal content, or attempts to manipulate search engines against their policies.</li>
        <li>No attempts to break, overload, or get around limits or security of the Service.</li>
        <li>You must follow the terms of the search engines and APIs the Service uses for you.</li>
      </ul>

      <h2>4. Credits</h2>
      <p>
        Actions such as URL submissions and AI page checks use credits. Credits for submissions that fail
        on our side are returned automatically. Credits have no cash value and are not refundable except
        where the law requires. [Add pricing and refund terms if you sell credits.]
      </p>

      <h2>5. Suspension and termination</h2>
      <p>
        We may suspend or close accounts that break these terms or put the Service or its integrations at
        risk. You can delete your account at any time in Settings.
      </p>

      <h2>6. Availability and changes</h2>
      <p>
        The Service is provided &quot;as is&quot;. Third-party APIs can change or stop working and we may change
        features. We&apos;ll give reasonable notice of material changes to these terms.
      </p>

      <h2>7. Liability</h2>
      <p>
        To the extent the law allows, we are not liable for indirect or consequential losses, or for
        decisions made by search engines. Our total liability is limited to [amount / fees paid in the
        last 12 months].
      </p>

      <h2>8. Law and contact</h2>
      <p>
        These terms are governed by the laws of [country/state]. Questions: [support email].
      </p>
    </LegalPage>
  );
}
