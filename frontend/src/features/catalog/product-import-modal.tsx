"use client";

import { useState, type ChangeEvent } from "react";
import * as XLSX from "xlsx";

export type ProductImportRow = {
  rowNumber: number;
  sheetName: string;
  sku: string;
  name: string;
  generatedSku: boolean;
};

export type ProductImportError = {
  rowNumber: number;
  sheetName: string;
  sku: string;
  message: string;
};

export type ProductImportResult = {
  created: number;
  skipped: number;
  failed: ProductImportError[];
};

type SheetImportSummary = {
  name: string;
  products: number;
  periods: number;
};

type ParsedProductSpreadsheet = {
  rows: ProductImportRow[];
  errors: ProductImportError[];
  sheets: SheetImportSummary[];
  duplicates: number;
  generatedSkus: number;
};

type ProductImportModalProps = {
  existingSkus: string[];
  onClose: () => void;
  onImport: (rows: ProductImportRow[]) => Promise<ProductImportResult>;
};

const MAX_ROWS = 500;

function normalizeLabel(value: unknown): string {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

function cellValue(value: unknown): string {
  return String(value ?? "").trim();
}

function generatedSkuFromName(name: string): string {
  let hash = 0;
  for (const character of name.toUpperCase()) {
    hash = (hash * 31 + character.charCodeAt(0)) >>> 0;
  }

  const slug = normalizeLabel(name).slice(0, 58) || "PRODUTO";
  return `IMP-${slug}-${hash.toString(36).toUpperCase()}`.slice(0, 80);
}

function formatRowError(error: ProductImportError): string {
  const location = `Aba ${error.sheetName}, linha ${error.rowNumber}`;
  return `${location}${error.sku ? ` (${error.sku})` : ""}: ${error.message}`;
}

export async function parseProductSpreadsheet(file: File): Promise<ParsedProductSpreadsheet> {
  const extension = file.name.toLowerCase().split(".").pop();
  if (!extension || !["xls", "xlsx"].includes(extension)) {
    throw new Error("Escolha a planilha original no formato .xlsx ou .xls.");
  }

  const workbook = XLSX.read(await file.arrayBuffer(), { type: "array" });
  const rows: ProductImportRow[] = [];
  const errors: ProductImportError[] = [];
  const sheets: SheetImportSummary[] = [];
  const seenSkus = new Set<string>();
  let duplicates = 0;
  let generatedSkus = 0;

  for (const sheetName of workbook.SheetNames) {
    const sheet = workbook.Sheets[sheetName];
    const matrix = XLSX.utils.sheet_to_json<unknown[]>(sheet, {
      header: 1,
      defval: "",
      raw: false,
    });
    const layoutRow = matrix.findIndex(
      (row) => normalizeLabel(row[0]) === "codigo" && normalizeLabel(row[1]) === "produtos",
    );

    if (layoutRow < 0) continue;

    const typeRow = matrix[layoutRow + 2] ?? [];
    const periods = typeRow.slice(2).filter((value) => normalizeLabel(value) === "estoque").length;
    let sheetProducts = 0;

    for (let index = layoutRow + 3; index < matrix.length; index += 1) {
      const values = matrix[index];
      const rawCode = cellValue(values[0]);
      const name = cellValue(values[1]);
      if (!rawCode && !name) continue;

      const rowNumber = index + 1;
      if (!name) {
        errors.push({
          rowNumber,
          sheetName,
          sku: rawCode,
          message: "A linha possui código, mas não possui descrição do produto.",
        });
        continue;
      }

      const sku = rawCode || generatedSkuFromName(name);
      const normalizedSku = sku.toUpperCase();
      if (seenSkus.has(normalizedSku)) {
        duplicates += 1;
        continue;
      }

      seenSkus.add(normalizedSku);
      if (!rawCode) generatedSkus += 1;
      rows.push({
        rowNumber,
        sheetName,
        sku,
        name,
        generatedSku: !rawCode,
      });
      sheetProducts += 1;
    }

    sheets.push({ name: sheetName, products: sheetProducts, periods });
  }

  if (!sheets.length) {
    throw new Error(
      "Nenhuma aba no modelo esperado foi encontrada. A planilha precisa ter uma linha com CODIGO e PRODUTOS.",
    );
  }
  if (rows.length > MAX_ROWS) {
    throw new Error(`A planilha pode conter no máximo ${MAX_ROWS} produtos por importação.`);
  }
  if (!rows.length) {
    throw new Error("As abas foram encontradas, mas não possuem produtos para cadastrar.");
  }

  return { rows, errors, sheets, duplicates, generatedSkus };
}

export default function ProductImportModal({
  existingSkus,
  onClose,
  onImport,
}: ProductImportModalProps) {
  const [fileName, setFileName] = useState("");
  const [rows, setRows] = useState<ProductImportRow[]>([]);
  const [errors, setErrors] = useState<ProductImportError[]>([]);
  const [sheetSummaries, setSheetSummaries] = useState<SheetImportSummary[]>([]);
  const [duplicateCount, setDuplicateCount] = useState(0);
  const [generatedSkuCount, setGeneratedSkuCount] = useState(0);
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
    setSheetSummaries([]);
    setDuplicateCount(0);
    setGeneratedSkuCount(0);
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
          sheetName: row.sheetName,
          sku: row.sku,
          message: "Este código já está cadastrado e foi ignorado.",
        });
        return false;
      });

      setRows(availableRows);
      setErrors([...parsed.errors, ...existingErrors]);
      setSheetSummaries(parsed.sheets);
      setDuplicateCount(parsed.duplicates);
      setGeneratedSkuCount(parsed.generatedSkus);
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
          O sistema reconhece as abas de controle e cadastra os produtos usando CODIGO e PRODUTOS.
        </p>

        <label className="file-picker">
          Planilha original
          <input accept=".xls,.xlsx" onChange={handleFileChange} type="file" />
          <span>{fileName || "Escolher arquivo .xlsx ou .xls"}</span>
        </label>

        <div className="import-help">
          <strong>Modelo reconhecido</strong>
          <span>As abas precisam conter a linha CODIGO / PRODUTOS. As colunas históricas ESTOQUE e PEDIDO são identificadas, mas o cadastro envia apenas os produtos.</span>
        </div>

        {isReading ? <p className="import-status">Lendo todas as abas...</p> : null}
        {parseError ? <p className="auth-error" role="alert">{parseError}</p> : null}

        {sheetSummaries.length ? (
          <div className="import-sheets" aria-label="Abas lidas">
            {sheetSummaries.map((sheet) => (
              <span key={sheet.name}>{sheet.name}: {sheet.products} produto(s), {sheet.periods} período(s)</span>
            ))}
          </div>
        ) : null}

        {rows.length ? (
          <div className="import-preview">
            <div className="import-summary">
              <strong>{rows.length} produto{rows.length === 1 ? "" : "s"} pronto{rows.length === 1 ? "" : "s"}</strong>
              <span>{errors.length ? `${errors.length} linha${errors.length === 1 ? "" : "s"} ignorada${errors.length === 1 ? "" : "s"}` : "Nenhuma linha inválida"}</span>
            </div>
            <div className="import-list" aria-label="Pré-visualização dos produtos">
              {rows.slice(0, 5).map((row) => (
                <div className="import-list-row" key={`${row.sheetName}-${row.rowNumber}-${row.sku}`}>
                  <strong>{row.name}</strong>
                  <span>{row.sku}{row.generatedSku ? " · código automático" : ` · ${row.sheetName}`}</span>
                </div>
              ))}
              {rows.length > 5 ? <span className="import-more">+ {rows.length - 5} produto(s)</span> : null}
            </div>
          </div>
        ) : null}

        {duplicateCount || generatedSkuCount ? (
          <div className="import-help">
            {duplicateCount ? <span>{duplicateCount} repetição(ões) entre abas foram consolidadas.</span> : null}
            {generatedSkuCount ? <span>{generatedSkuCount} produto(s) sem código receberam um código automático.</span> : null}
          </div>
        ) : null}

        {errors.length ? (
          <div className="import-errors" role="status">
            <strong>Linhas ignoradas</strong>
            {errors.slice(0, 4).map((error) => <span key={`${error.sheetName}-${error.rowNumber}-${error.sku}`}>{formatRowError(error)}</span>)}
            {errors.length > 4 ? <span>+ {errors.length - 4} linha(s) com problema</span> : null}
          </div>
        ) : null}

        {result ? (
          <div className="import-result" role="status">
            <strong>Importação concluída</strong>
            <span>{result.created} cadastrado(s) · {totalIgnored} ignorado(s) ou com erro.</span>
            {result.failed.slice(0, 3).map((error) => <span key={`result-${error.sheetName}-${error.rowNumber}-${error.sku}`}>{formatRowError(error)}</span>)}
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
