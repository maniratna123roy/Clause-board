import { BadgeCheck, FileSearch, GitMerge, LockKeyhole, PencilRuler, Sparkles } from "lucide-react";

import { AccessExhibit } from "@/components/marketing/access-exhibit";
import { AiExhibit } from "@/components/marketing/ai-exhibit";
import { ApprovalSequence } from "@/components/marketing/approval-sequence";
import { CtaBand } from "@/components/marketing/cta-band";
import { DemoAccounts } from "@/components/marketing/demo-accounts";
import { EditingExhibit } from "@/components/marketing/editing-exhibit";
import { EvidenceExhibit } from "@/components/marketing/evidence-exhibit";
import { Faq } from "@/components/marketing/faq";
import { FeatureGrid } from "@/components/marketing/feature-grid";
import { Hero } from "@/components/marketing/hero";
import { MergeExhibit } from "@/components/marketing/merge-exhibit";
import { RolesTable } from "@/components/marketing/roles-table";
import { SectionIntro } from "@/components/marketing/section-intro";
import { SecurityNotes } from "@/components/marketing/security-notes";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteNav } from "@/components/marketing/site-nav";

export default function LandingPage() {
  return (
    <div className="min-h-dvh overflow-hidden">
      <SiteNav />
      <main>
        <Hero />

        <section className="border-y border-field-line bg-field-soft py-20 lg:py-28">
          <div className="mx-auto max-w-[1280px] px-6">
            <SectionIntro
              eyebrow="One quiet workspace"
              title="Everything a matter needs, without the noise."
              tone="plum"
              icon={Sparkles}
            >
              <p>
                Drafting, review, evidence and approvals sit in one place. Each part is
                built to answer a question a lawyer asks every day.
              </p>
            </SectionIntro>
            <div className="mt-10">
              <FeatureGrid />
            </div>
          </div>
        </section>

        <section className="mx-auto grid max-w-[1280px] gap-10 px-6 py-20 lg:grid-cols-12 lg:py-28">
          <div className="lg:col-span-5">
            <SectionIntro eyebrow="Access" title="Each case is separate." tone="teal" icon={LockKeyhole}>
              <p>
                Firms never see each other&apos;s work, and inside a firm only people added
                to a case can open it.
              </p>
              <p>
                Roles are partner, editor and invited reviewer. Removing someone applies at
                once, including tabs they already have open.
              </p>
            </SectionIntro>
          </div>
          <div className="lg:col-span-7">
            <AccessExhibit />
          </div>
        </section>

        <section id="evidence" className="border-y border-field-line bg-field-soft py-20 lg:py-28">
          <div className="mx-auto grid max-w-[1280px] gap-10 px-6 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <SectionIntro eyebrow="Evidence" title="Every value has a source." tone="ochre" icon={FileSearch}>
                <p>
                  The review table lists each date, amount and term with the sentence it
                  came from and the version of the file.
                </p>
              </SectionIntro>
            </div>
            <div className="lg:col-span-7">
              <EvidenceExhibit />
            </div>
          </div>
        </section>

        <section id="merging" className="mx-auto max-w-[1280px] px-6 py-20 lg:py-28">
          <SectionIntro eyebrow="Merging" title="One clause, three drafts." tone="plum" icon={GitMerge}>
            <p>
              Compare two drafts against their shared starting copy. Changes in different
              clauses combine automatically; when both people changed the same clause, both
              versions stay on screen until someone decides.
            </p>
          </SectionIntro>
          <div className="mt-8">
            <MergeExhibit />
          </div>
        </section>

        <section id="approval" className="border-y border-field-line bg-field-soft py-20 lg:py-28">
          <div className="mx-auto max-w-[1280px] px-6">
            <SectionIntro eyebrow="Approval" title="Approval covers exact versions." tone="baize" icon={BadgeCheck}>
              <p>
                A partner approves the combined text built from two named branch versions.
                Merge uses that approval once, in a single transaction.
              </p>
            </SectionIntro>
            <div className="mt-8">
              <ApprovalSequence />
            </div>
          </div>
        </section>

        <section className="mx-auto grid max-w-[1280px] gap-10 px-6 py-20 lg:grid-cols-12 lg:py-28">
          <div className="lg:col-span-5">
            <SectionIntro eyebrow="Live editing" title="Editing together without losing work." tone="sky" icon={PencilRuler}>
              <p>
                Everyone sees changes as they&apos;re confirmed. Work typed while offline
                waits in the browser and is sent when the connection returns.
              </p>
            </SectionIntro>
          </div>
          <div className="lg:col-span-7">
            <EditingExhibit />
          </div>
        </section>

        <section className="border-y border-field-line bg-field-soft py-20 lg:py-28">
          <div className="mx-auto grid max-w-[1280px] gap-10 px-6 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <SectionIntro eyebrow="AI proposals" title="Suggestions you decide on." tone="rose" icon={Sparkles}>
                <p>
                  AI suggestions are proposals. Nothing changes until a person accepts, and
                  an answer that arrives after the text changed is discarded.
                </p>
              </SectionIntro>
            </div>
            <div className="lg:col-span-7">
              <AiExhibit />
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-[1120px] space-y-10 px-6 py-20 lg:py-28">
          <div className="space-y-14 rounded-[30px] border border-rule bg-sheet p-6 text-graphite shadow-[0_28px_70px_-46px_rgba(0,0,0,0.6)] sm:p-10">
            <div>
              <h2 className="text-[30px]">What we protect, and what we can&apos;t.</h2>
              <div className="mt-6">
                <SecurityNotes />
              </div>
            </div>
            <div>
              <h2 className="text-[30px]">Who can do what.</h2>
              <div className="mt-6">
                <RolesTable />
              </div>
            </div>
            <div>
              <h2 className="text-[30px]">Demo accounts.</h2>
              <div className="mt-6">
                <DemoAccounts />
              </div>
            </div>
            <div id="faq">
              <h2 className="text-[30px]">Questions.</h2>
              <div className="mt-6">
                <Faq />
              </div>
            </div>
          </div>
          <CtaBand />
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
