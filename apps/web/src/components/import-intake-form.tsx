"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  createImportJob,
  getImportSourceLabel,
  type DataSource,
  type ImportSourceType,
  type SubjectRecord,
  uploadImportAsset,
} from "../lib/api";

type ImportIntakeFormProps = {
  subjects: SubjectRecord[];
  source: DataSource;
  activeSubjectId?: string;
};

const sourceOptions: { value: ImportSourceType; note: string }[] = [
  { value: "chat", note: "适合聊天导出文本、JSON 或压缩包。" },
  { value: "image", note: "适合照片整理包、截图和图像资料。" },
  { value: "video", note: "适合纪念片段、短视频和录像。" },
  { value: "audio", note: "适合语音片段、录音和播客素材。" },
  { value: "archive", note: "适合混合资料包，后续再做拆分。" },
];

export function ImportIntakeForm({
  subjects,
  source,
  activeSubjectId,
}: ImportIntakeFormProps) {
  const router = useRouter();
  const [subjectId, setSubjectId] = useState(activeSubjectId ?? subjects[0]?.id ?? "");
  const [sourceType, setSourceType] = useState<ImportSourceType>("chat");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileInputKey, setFileInputKey] = useState(0);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const canSubmit = Boolean(subjectId && selectedFile && source === "live");

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!subjectId) {
      setFeedback("请先选择要入册的人物档案。");
      return;
    }

    if (!selectedFile) {
      setFeedback("请先选择一个要上传的文件。");
      return;
    }

    if (source !== "live") {
      setFeedback("当前是演示数据模式。等后端连上后，这里会真实创建导入任务并写入本地存储。");
      return;
    }

    setFeedback(null);
    startTransition(async () => {
      try {
        const job = await createImportJob({
          subjectId,
          sourceType,
          originalFilename: selectedFile.name,
        });
        await uploadImportAsset(job.id, selectedFile);
        setSelectedFile(null);
        setFileInputKey((current) => current + 1);
        setFeedback(`已提交 ${getImportSourceLabel(sourceType)} 导入：${selectedFile.name}`);
        router.replace(`/imports?subject=${subjectId}&job=${job.id}`);
        router.refresh();
      } catch (error) {
        setFeedback(error instanceof Error ? error.message : "导入失败，请稍后再试。");
      }
    });
  }

  return (
    <form className="panel intake-form" onSubmit={handleSubmit}>
      <div className="panel-header-row">
        <div>
          <p className="eyebrow">Intake Desk</p>
          <h3 className="panel-title">资料入册台</h3>
        </div>
        <span className="note-badge">本地文件存储</span>
      </div>

      {source === "fallback" ? (
        <div className="feedback-banner" role="status">
          当前页面展示的是演示模式。表单结构和文件规则已经就位，等真实数据接上就能直接使用。
        </div>
      ) : null}

      {feedback ? (
        <div className="feedback-banner feedback-banner-strong" role="status">
          {feedback}
        </div>
      ) : null}

      <div className="field-grid">
        <div className="field">
          <label htmlFor="subjectId">人物档案</label>
          <select
            id="subjectId"
            name="subjectId"
            value={subjectId}
            onChange={(event) => setSubjectId(event.target.value)}
          >
            {subjects.map((subject) => (
              <option key={subject.id} value={subject.id}>
                {subject.name}
              </option>
            ))}
          </select>
        </div>

        <div className="field field-wide">
          <label htmlFor="sourceType">资料类型</label>
          <div id="sourceType" className="choice-row">
            {sourceOptions.map((option) => (
              <button
                key={option.value}
                type="button"
                className={`chip${sourceType === option.value ? " chip-active" : ""}`}
                aria-pressed={sourceType === option.value}
                onClick={() => setSourceType(option.value)}
              >
                {getImportSourceLabel(option.value)}
              </button>
            ))}
          </div>
          <p className="field-hint">
            {sourceOptions.find((option) => option.value === sourceType)?.note}
          </p>
        </div>

        <div className="field field-wide">
          <label htmlFor="file">选择文件</label>
          <input
            id="file"
            key={fileInputKey}
            className="file-input"
            name="file"
            type="file"
            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
          />
          <p className="field-hint">
            {selectedFile
              ? `已选择：${selectedFile.name} · ${(selectedFile.size / 1024).toFixed(1)} KB`
              : "文件大小建议控制在 25MB 内，类型会根据资料种类做基础校验。"}
          </p>
        </div>
      </div>

      <div className="intake-footer">
        <div className="selection-card">
          <span className="selection-label">当前将创建</span>
          <strong>{getImportSourceLabel(sourceType)} 导入任务</strong>
          <span className="selection-meta">
            目标人物：{subjects.find((subject) => subject.id === subjectId)?.name ?? "未选择"}
          </span>
        </div>

        <div className="form-actions">
          <button
            className="secondary-button"
            type="button"
            onClick={() => {
              setSelectedFile(null);
              setFileInputKey((current) => current + 1);
            }}
          >
            清空文件
          </button>
          <button className="primary-button" type="submit" disabled={!canSubmit || isPending}>
            {isPending ? "正在入册..." : "创建导入任务"}
          </button>
        </div>
      </div>
    </form>
  );
}
