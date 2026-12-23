import Link from "next/link";
import type { LocalPage } from "@/lib/local-pages";

// Renders the authored body of a page (answer, sections, 3 questions, sources). Links inside the text are
// written as [text](/path). Everything here sits inside <main>; fixed blocks (form, galleries, link lists,
// call-to-action band) stay outside it so the words of each page are its own.

const LINK = /\[([^\]]+)\]\((\/[^)\s]*)\)/g;

function Rich({ text }: { text: string }) {
  const out: React.ReactNode[] = [];
  let last = 0;
  let m: RegExpExecArray | null;
  LINK.lastIndex = 0;
  while ((m = LINK.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(
      <Link key={m.index} href={m[2]} className="text-brand-gold underline underline-offset-4 hover:text-brand-light">
        {m[1]}
      </Link>,
    );
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return <>{out}</>;
}

export default function LocalBody({ page, faqTitle }: { page: LocalPage; faqTitle: string }) {
  return (
    <article className="space-y-12">
      <p className="text-brand-light/90 text-xl leading-[1.7] text-pretty">
        <Rich text={page.answer} />
      </p>

      {page.sections.map((s) => (
        <section key={s.heading}>
          <h2
            className="font-display text-brand-light"
            style={{ fontSize: "clamp(1.6rem, 3vw, 2.2rem)", lineHeight: 1.12 }}
          >
            {s.heading}
          </h2>
          <div className="mt-5 space-y-5">
            {s.paragraphs.map((p, i) => (
              <p key={i} className="text-brand-light/80 text-lg leading-[1.75] text-pretty">
                <Rich text={p} />
              </p>
            ))}
          </div>
        </section>
      ))}

      <section>
        <h2 className="font-display text-brand-light text-2xl lg:text-3xl">{faqTitle}</h2>
        <dl className="mt-5 space-y-5">
          {page.faqs.map((f) => (
            <div key={f.q} className="p-5 border border-white/10 rounded-sm">
              <dt className="font-display text-lg text-brand-light">{f.q}</dt>
              <dd className="mt-2 text-brand-light/75 leading-relaxed text-pretty">
                <Rich text={f.a} />
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <p className="text-xs text-brand-light/50 leading-relaxed">
        Sources: {page.sources} Updated {page.updated}.
      </p>
    </article>
  );
}

/** Plain-text version of the 3 questions, for FAQPage schema. */
export function plainFaqs(page: LocalPage) {
  return page.faqs.map((f) => ({ q: f.q.replace(LINK, "$1"), a: f.a.replace(LINK, "$1") }));
}
