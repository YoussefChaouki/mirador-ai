import type { Metadata } from "next";
import { Launcher } from "@/components/launcher";

export const metadata: Metadata = { title: "Analyze a system" };

export default function AnalyzePage() {
  return <Launcher />;
}
