import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

const REPO = "https://github.com/tjromack/pub-benchmark";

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
              <a href={REPO}>GitHub</a>
            </nav>
          </div>
        </header>
        <main className="wrap">{children}</main>
        <footer className="site">
          <div className="wrap">
            Questions about public SEC filings and CMS manual chapters. Nothing here is investment, medical or legal
            advice. Every number on this site is read from the dataset and recorded runs, and reproduces from a clean
            clone with no API key.
            <p className="links">
              <a href={REPO}>Source and data on GitHub</a> · <a href={`${REPO}/blob/main/docs/CASE-STUDY.md`}>Case study</a>
              {" · "}Code MIT, dataset CC BY 4.0.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
