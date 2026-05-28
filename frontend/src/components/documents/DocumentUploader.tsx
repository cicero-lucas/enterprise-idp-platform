"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, X, FileText, Image, Table } from "lucide-react";
import { useUploadDocument } from "@/hooks/useDocuments";
import clsx from "clsx";

const ACCEPTED_TYPES: Record<string, string> = {
  "application/pdf": "PDF",
  "image/jpeg": "JPEG",
  "image/png": "PNG",
  "image/tiff": "TIFF",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "XLSX",
  "text/csv": "CSV",
};

const FILE_ICONS: Record<string, React.ElementType> = {
  PDF: FileText,
  JPEG: Image,
  PNG: Image,
  TIFF: Image,
  XLSX: Table,
  CSV: Table,
};

export function DocumentUploader() {
  const [isOpen, setIsOpen] = useState(false);
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const { mutate: upload, isLoading } = useUploadDocument();

  const onDrop = useCallback((accepted: File[]) => {
    setPendingFiles((prev) => [...prev, ...accepted]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: Object.fromEntries(Object.keys(ACCEPTED_TYPES).map((k) => [k, []])),
    maxSize: 50 * 1024 * 1024,
    multiple: true,
  });

  const handleUpload = () => {
    pendingFiles.forEach((file) => {
      upload({
        file,
        request: {
          file_name: file.name,
          content_type: file.type,
          file_size: file.size,
        },
      });
    });
    setPendingFiles([]);
    setIsOpen(false);
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        <Upload className="w-4 h-4" />
        Enviar Documento
      </button>
    );
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 rounded-2xl border border-gray-800 w-full max-w-lg">
        <div className="flex items-center justify-between p-4 border-b border-gray-800">
          <h2 className="font-semibold text-white">Enviar Documentos</h2>
          <button onClick={() => { setIsOpen(false); setPendingFiles([]); }} className="text-gray-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-4 space-y-4">
          <div
            {...getRootProps()}
            className={clsx(
              "border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors",
              isDragActive ? "border-blue-500 bg-blue-500/10" : "border-gray-700 hover:border-gray-600"
            )}
          >
            <input {...getInputProps()} />
            <Upload className="w-8 h-8 text-gray-500 mx-auto mb-2" />
            <p className="text-sm text-gray-400">
              {isDragActive ? "Solte os arquivos aqui" : "Arraste arquivos ou clique para selecionar"}
            </p>
            <p className="text-xs text-gray-600 mt-1">PDF, JPEG, PNG, TIFF, XLSX, CSV • Máx. 50MB</p>
          </div>

          {pendingFiles.length > 0 && (
            <div className="space-y-2 max-h-40 overflow-y-auto">
              {pendingFiles.map((file, i) => {
                const typeKey = ACCEPTED_TYPES[file.type] ?? "PDF";
                const Icon = FILE_ICONS[typeKey] ?? FileText;
                return (
                  <div key={i} className="flex items-center gap-3 bg-gray-800 rounded-lg p-2">
                    <Icon className="w-4 h-4 text-blue-400 shrink-0" />
                    <span className="text-sm text-gray-300 truncate flex-1">{file.name}</span>
                    <span className="text-xs text-gray-500">{(file.size / 1024).toFixed(0)}KB</span>
                    <button onClick={() => setPendingFiles((p) => p.filter((_, j) => j !== i))} className="text-gray-600 hover:text-red-400">
                      <X className="w-3 h-3" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}

          <button
            onClick={handleUpload}
            disabled={pendingFiles.length === 0 || isLoading}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:cursor-not-allowed text-white py-2.5 rounded-lg text-sm font-medium transition-colors"
          >
            {isLoading ? "Enviando..." : `Enviar ${pendingFiles.length} arquivo(s)`}
          </button>
        </div>
      </div>
    </div>
  );
}
