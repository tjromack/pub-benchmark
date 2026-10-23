import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "pub-benchmark",
  description: "An open, versioned dataset and leaderboard for one question: when the answer isn't in the document, does the model say so?",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="site">
          <div className="wrap">
            <Link className="name" href="/">pub-benchmark</Link>
            <nav aria-label="Main">
              <Link href="/">Leaderboard</Link>
              <Link href="/items/">Items</Link>
              <Link href="/methodology/">Methodology</Link>
              <Link href="/limitations/">Limitations</Link>
              <Link href="/guide/">Labeling guide</Link>
            </nav>
          </div>
        </header>
        <main className="wrap">{children}</main>
        <footer className="site">
          <div className="wrap">
            Questions about public SEC filings and CMS manual chapters. Nothing here is investment, medical or legal
            advice. Every number on this site is read from the dataset and recorded runs, and reproduces from a clean
            clone with no API key.
          </div>
        </footer>
      </body>
    </html>
  );
}
