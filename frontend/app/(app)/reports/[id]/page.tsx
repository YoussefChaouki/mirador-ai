import type { Metadata } from "next";
import Link from "next/link";
import { Message } from "@/components/message";
import { ReportView } from "@/components/report/report-view";
import { ApiError, getReportSummary } from "@/lib/api";
import type { ThreatReportSummary } from "@/lib/schemas";

export const metadata: Metadata = { title: "Threat report" };

interface Props {
  params: Promise<{ id: string }>;
}

export default async function ReportPage({ params }: Props) {
  const { id } = await params;
  let report: ThreatReportSummary;
  try {
    report = await getReportSummary(id);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return (
        <Message title="This report does not exist">
          <p>
            A report is saved only once its analysis is complete.{" "}
            <Link className="link font-semibold" href="/history">See all reports</Link>
          </p>
        </Message>
      );
    }
    return (
      <Message title="The report could not be loaded">
        <p>The API did not answer as expected. Reload the page in a moment.</p>
      </Message>
    );
  }
  return <ReportView report={report} />;
}
