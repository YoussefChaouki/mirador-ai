import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { LiveRun } from "@/components/run/live-run";

export const metadata: Metadata = { title: "Analysis" };

interface Props {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ target?: string }>;
}

export default async function RunPage({ params, searchParams }: Props) {
  const { id } = await params;
  const target = (await searchParams).target?.trim();
  if (!target || target.length < 20) {
    redirect("/analyze");
  }
  return <LiveRun sessionId={id} target={target} />;
}
