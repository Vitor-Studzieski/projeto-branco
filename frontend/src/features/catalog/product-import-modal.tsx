"use client";

import { useState, type ChangeEvent } from "react";
import * as XLSX from "xlsx";

export type ProductImportRow = {
  rowNumber: number;
  sku: string;
  name: string;
  reorder_lead_time_days?: number;
  safety_coverage_days?: number;
};

export type ProductImportError = {
  rowNumber: number;
  sku: string;
  message: string;
};

export type ProductImportResult = {
  created: number;
  skipped: number;
  failed: ProductImportError[];
};

type ProductImportModalProps = {
  existingSkus: string[];
  onClose: () => void;
  onImport: (rows: ProductImportRow[]) => Promise<ProductImportResult>;
};

const MAX_ROWS = 500;

const headerAliases = {
  sku: ["sku", "codigo", "codigoproduto", "codigoembalagem", "item"],
  name: ["nome", "name", "produto", "descricao", "descricaoproduto"],
  reorderLeadTime: [
    "reorderleadtimedays",
    "prazodeentrega",
    "diasdeentrega",
    "leadtime",
  ],
  safetyCoverage: [
    "safetycoveragedays",
    "diasdeseguranca",
    "diasdecoberturaseguranca",
    "coberturadeseguranca",
  ],
} as const;

function normalizeHeader(value: unknown): string {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

function cellValue(value: unknown): string {
  return String(value ?? "").trim();
}

function findColumn(headers: string[], aliases: readonly string[]): number {
  return headers.findIndex((header) => aliases.includes(header));
}

function parseOptionalDays(value: unknown, label: string): number | undefined {
  const text = cellValue(value);
  if (!text) return undefined;

  const parsed = Number(text.replace(",", "."));
  if (!Number.isInteger(parsed) || parsed < 0 || parsed > 365) {
    throw new Error(`${label} deve ser um número inteiro entre 0 e 365.`);
  }
  return parsed;
}

export async function parseProductSpreadsheet(file: File): Promise<{
  rows: ProductImportRow[];
  errors: ProductImportError[];
}> {
  const extension = file.name.toLowerCase().split(".").pop();
  if (!extension || !["csv", "xls", "xlsx"].includes(extension)) {
    throw new Error("Escolha uma planilha no formato .xlsx, .xls ou .csv.");
  }

  const workbook = XLSX.read(await file.arrayBuffer(), { type: "array" });
  const firstSheetName = workbook.SheetNames[0];
  if (!firstSheetName) throw new Error("A planilha não possui nenhuma aba.");

  const sheet = workbook.Sheets[firstSheetName];
  const matrix = XLSX.utils.sheet_to_json<unknown[]>(sheet, {
    header: 1,
    defval: "",
    raw: false,
  });
  if (!matrix.length) throw new Error("A planilha está vazia.");

  const headers = matrix[0].map(normalizeHeader);
  const skuColumn = findColumn(headers, headerAliases.sku);
  const nameColumn = findColumn(headers, headerAliases.name);
  const reorderLeadTimeColumn = findColumn(headers, headerAliases.reorderLeadTime);
  const safetyCoverageColumn = findColumn(headers, headerAliases.safetyCoverage);

  if (skuColumn < 0 || nameColumn < 0) {
    throw new Error(
      "A primeira linha precisa conter as colunas obrigatórias SKU e Nome do produto.",
    );
  }

  const rows: ProductImportRow[] = [];
  const errors: ProductImportError[] = [];
  const seenSkus = new Set<string>();

  for (let index = 1; index < matrix.length; index += 1) {
    const values = matrix[index];
    if (values.every((value) => !cellValue(value))) continue;

    const rowNumber = index + 1;
    const sku = cellValue(values[skuColumn]);
    const name = cellValue(values[nameColumn]);
    const normalizedSku = sku.toUpperCase();

    try {
      if (!sku) throw new Error("O SKU é obrigatório.");
      if (!name) throw new Error("O nome do produto é obrigatório.");
      if (seenSkus.has(normalizedSku)) {
        throw new Error("O SKU aparece mais de uma vez na planilha.");
      }

      const reorderLeadTime = parseOptionalDays(
        values[reorderLeadTimeColumn],
        "Prazo de entrega",
      );
      const safetyCoverage = parseOptionalDays(
        values[safetyCoverageColumn],
        "Cobertura de segurança",
      );

      seenSkus.add(normalizedSku);
      rows.push({
        rowNumber,
        sku,
        name,
        ...(reorderLeadTime === undefined
          ? {}
          : { reorder_lead_time_days: reorderLeadTime }),
        ...(safetyCoverage === undefined
          ? {}
          : { safety_coverage_days: safetyCoverage }),
      });
    } catch (cause) {
      errors.push({
        rowNumber,
        sku,
        message: cause instanceof Error ? cause.message : "Linha inválida.",
      });
    }
  }

  if (rows.length + errors.length > MAX_ROWS) {
    throw new Error(`A planilha pode conter no máximo ${MAX_ROWS} produtos por importação.`);
  }

  if (!rows.length && errors.length) {
    throw new Error("Nenhum produto válido foi encontrado na planilha.");
  }
  if (!rows.length) throw new Error("A planilha não possui linhas de produtos.");

  return { rows, errors };
}

function formatImportError(error: ProductImportError): string {
  return `Linha ${error.rowNumber}${error.sku ? ` (${error.sku})` : ""}: ${error.message}`;
}

export default function ProductImportModal({
  existingSkus,
  onClose,
  onImport,
}: ProductImportModalProps) {
  const [fileName, setFileName] = useState("");
  const [rows, setRows] = useState<ProductImportRow[]>([]);
  const [errors, setErrors] = useState<ProductImportError[]>([]);
  const [parseError, setParseError] = useState<string | null>(null);
  const [result, setResult] = useState<ProductImportResult | null>(null);
  const [isReading, setIsReading] = useState(false);
  const [isImporting, setIsImporting] = useState(false);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    setFileName(file.name);
    setRows([]);
    setErrors([]);
    setResult(null);
    setParseError(null);
    setIsReading(true);

    try {
      const parsed = await parseProductSpreadsheet(file);
      const existing = new Set(existingSkus.map((sku) => sku.trim().toUpperCase()));
      const existingErrors: ProductImportError[] = [];
      const availableRows = parsed.rows.filter((row) => {
        if (!existing.has(row.sku.trim().toUpperCase())) return true;
        existingErrors.push({
          rowNumber: row.rowNumber,
          sku: row.sku,
          message: "Este SKU já está cadastrado e foi ignorado.",
        });
        return false;
      });
      setRows(availableRows);
      setErrors([...parsed.errors, ...existingErrors]);
    } catch (cause) {
      setParseError(cause instanceof Error ? cause.message : "Não foi possível ler a planilha.");
    } finally {
      setIsReading(false);
    }
  }

  async function handleImport() {
    if (!rows.length) return;
    setIsImporting(true);
    setResult(null);
    try {
      setResult(await onImport(rows));
    } catch (cause) {
      setParseError(cause instanceof Error ? cause.message : "Não foi possível importar os produtos.");
    } finally {
      setIsImporting(false);
    }
  }

  const totalIgnored = errors.length + (result?.skipped ?? 0) + (result?.failed.length ?? 0);

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <section
        className="request-modal import-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-title"
        onClick={(event) => event.stopPropagation()}
      >
        <button className="modal-close" onClick={onClose} aria-label="Fechar" type="button">×</button>
        <p className="eyebrow">CATÁLOGO</p>
        <h2 id="import-title">Importar planilha</h2>
        <p className="modal-copy">
          Leia sua planilha e cadastre várias embalagens de uma vez. O arquivo não sai do navegador.
        </p>

        <label className="file-picker">
          Arquivo da planilha
          <input accept=".csv,.xls,.xlsx" onChange={handleFileChange} type="file" />
          <span>{fileName || "Escolher arquivo .xlsx, .xls ou .csv"}</span>
        </label>

        <div className="import-help">
          <strong>Formato esperado</strong>
          <span>Obrigatórias: SKU e Nome. Opcionais: Prazo de entrega e Cobertura de segurança, em dias.</span>
        </div>

        {isReading ? <p className="import-status">Lendo a planilha...</p> : null}
        {parseError ? <p className="auth-error" role="alert">{parseError}</p> : null}

        {rows.length ? (
          <div className="import-preview">
            <div className="import-summary">
              <strong>{rows.length} produto{rows.length === 1 ? "" : "s"} pronto{rows.length === 1 ? "" : "s"}</strong>
              <span>{errors.length ? `${errors.length} linha${errors.length === 1 ? "" : "s"} ignorada${errors.length === 1 ? "" : "s"}` : "Nenhuma linha inválida"}</span>
            </div>
            <div className="import-list" aria-label="Pré-visualização dos produtos">
              {rows.slice(0, 5).map((row) => (
                <div className="import-list-row" key={`${row.rowNumber}-${row.sku}`}>
                  <strong>{row.name}</strong>
                  <span>{row.sku}</span>
                </div>
              ))}
              {rows.length > 5 ? <span className="import-more">+ {rows.length - 5} produto(s)</span> : null}
            </div>
          </div>
        ) : null}

        {errors.length ? (
          <div className="import-errors" role="status">
            <strong>Linhas ignoradas</strong>
            {errors.slice(0, 4).map((error) => <span key={`${error.rowNumber}-${error.sku}`}>{formatImportError(error)}</span>)}
            {errors.length > 4 ? <span>+ {errors.length - 4} linha(s) com problema</span> : null}
          </div>
        ) : null}

        {result ? (
          <div className="import-result" role="status">
            <strong>Importação concluída</strong>
            <span>{result.created} cadastrado(s) · {totalIgnored} ignorado(s) ou com erro.</span>
            {result.failed.slice(0, 3).map((error) => <span key={`result-${error.rowNumber}-${error.sku}`}>{formatImportError(error)}</span>)}
          </div>
        ) : null}

        <div className="import-actions">
          <button className="secondary-button import-cancel" onClick={onClose} type="button">Cancelar</button>
          <button className="primary-button full-width" disabled={!rows.length || isReading || isImporting} onClick={handleImport} type="button">
            {isImporting ? "Cadastrando..." : "Cadastrar produtos"} <span>→</span>
          </button>
        </div>
      </section>
    </div>
  );
}
