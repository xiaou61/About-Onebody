"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  getImportSourceLabel,
  getImportStatusLabel,
  runImportJob,
  type DataSource,
  type ImportJobRecord,
} from "../lib/api";

type ImportRunButtonProps = {
  job: ImportJobRecord;
  source: DataSource;
};

function getImportRunHint(job: ImportJobRecord): string {
  if (job.status === "completed") {
    return "这份资料已经完成解析，可以去记忆目录查看新入册的事实、画像和语气样本。";
  }

  if (job.status === "processing") {
    return "后台正在把片段整理成长期记忆，稍后刷新页面就能看到结果。";
  }

  if (job.status === "failed") {
    return "上一次解析没有完成。确认文件格式后，可以直接重新解析这份资料。";
  }

  if (job.source_type === "image" || job.source_type === "video" || job.source_type === "audio") {
    return `${getImportSourceLabel(job.source_type)} 当前先支持上传入册，自动解析会在下一阶段接入。`;
  }

  return "上传完成后，这里会把文本资料解析成可检索、可追溯的长期记忆。";
}

export function ImportRunButton({ job, source }: ImportRunButtonProps) {
  const router = useRouter();
  const [feedback, setFeedback] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const isRunnableSource = job.source_type === "chat" || job.source_type === "archive";
  const canRun =
    source === "live" && isRunnableSource && (job.status === "uploaded" || job.status === "failed");

  function handleRun() {
    if (!canRun) {
      return;
    }

    setFeedback(null);
    startTransition(async () => {
      try {
        await runImportJob(job.id);
        setFeedback("解析完成，这批资料已经写入长期记忆。");
        router.refresh();
      } catch (error) {
        setFeedback(error instanceof Error ? error.message : "解析失败，请稍后再试。");
      }
    });
  }

  return (
    <div className="import-run-card">
      <p className="field-hint">{getImportRunHint(job)}</p>

      {feedback ? (
        <div className="feedback-banner feedback-banner-strong" role="status">
          {feedback}
        </div>
      ) : null}

      <div className="import-run-actions">
        <span className="note-badge">{getImportStatusLabel(job.status)}</span>
        <div className="form-actions">
          {job.status === "completed" ? (
            <a className="secondary-button" href="/memories">
              查看记忆目录
            </a>
          ) : null}
          {job.status !== "completed" ? (
            <button className="primary-button" type="button" disabled={!canRun || isPending} onClick={handleRun}>
              {isPending ? "正在解析..." : job.status === "failed" ? "重新解析" : "开始解析"}
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
