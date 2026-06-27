import LinkButton from "@/components/link-button";
import {
  Briefcase,
  Brain,
  BarChart3,
  FileText,
  ArrowRight,
} from "lucide-react";

const features = [
  {
    icon: Brain,
    title: "AI-Powered Analysis",
    description: "Upload your CV and let AI extract your skills, experience, and education automatically.",
  },
  {
    icon: BarChart3,
    title: "Smart Matching",
    description: "Jobs are ranked against your profile with detailed scoring across multiple factors.",
  },
  {
    icon: FileText,
    title: "Skill Gap Reports",
    description: "Identify missing skills and get personalized learning recommendations.",
  },
  {
    icon: Briefcase,
    title: "Multi-Source Search",
    description: "Search jobs from multiple platforms including JSearch API and company career pages.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex flex-col">
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-background to-muted/30">
        <div className="mx-auto max-w-7xl px-4 py-24 sm:px-6 sm:py-32 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
              Your AI Job Discovery Agent
            </h1>
            <p className="mt-6 text-lg leading-8 text-muted-foreground">
              Upload your CV once. Get personalized job recommendations ranked by AI.
              Discover skill gaps and learning paths to land your dream role.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-4">
              <LinkButton size="lg" href="/register">
                Get Started <ArrowRight className="ml-2 h-4 w-4" />
              </LinkButton>
              <LinkButton size="lg" variant="outline" href="/login">Log in</LinkButton>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight">
              Everything you need to find the right job
            </h2>
            <p className="mt-4 text-muted-foreground">
              A complete AI-powered job search platform built for modern professionals.
            </p>
          </div>
          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-8 sm:grid-cols-2 lg:mx-0 lg:max-w-none lg:grid-cols-4">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <div key={feature.title} className="relative rounded-2xl border bg-card p-6 shadow-sm">
                  <Icon className="h-8 w-8 text-primary" />
                  <h3 className="mt-4 font-semibold">{feature.title}</h3>
                  <p className="mt-2 text-sm text-muted-foreground">
                    {feature.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="border-t bg-muted/30 py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight">
              Ready to find your next role?
            </h2>
            <p className="mt-4 text-muted-foreground">
              Join JobPilot and let AI do the heavy lifting in your job search.
            </p>
            <div className="mt-8">
              <LinkButton size="lg" href="/register">
                Start for free <ArrowRight className="ml-2 h-4 w-4" />
              </LinkButton>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
