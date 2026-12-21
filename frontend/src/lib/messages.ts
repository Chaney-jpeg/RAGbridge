import { ApiError } from "./api";

const BY_STATUS: Record<number, string> = {
  0: "We can't reach the server. Check your connection, or make sure the API is running.",
  401: "Your sign-in token is invalid or has expired. Sign in again with a new one.",
  403: "Your account isn't registered for this application. Ask your administrator.",
  413: "That file is too large. The usual limit is 10 MB.",
  415: "Only PDF and Word (.docx) files are supported.",
  422: "Something in that request wasn't valid. Check what you entered and try again.",
};

const FAILURES: Record<string, string> = {
  encrypted_document:
    "The file is password protected. Upload an unlocked copy.",
  no_extractable_text:
    "No text was found. Scanned pages and images can't be read yet.",
  document_page_limit_exceeded: "The PDF is over the 500-page limit.",
  document_parse_failed: "The file appears to be damaged.",
  invalid_document: "This isn't a valid Word document.",
  embedding_provider_not_configured:
    "The AI service isn't set up. Ask your administrator.",
  embedding_provider_unavailable:
    "The AI service was unavailable. Try uploading again later.",
};

export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError))
    return "Something went wrong. Please try again.";
  return BY_STATUS[error.status] ?? error.message;
}

export function failureMessage(code: string | null): string {
  return (
    FAILURES[code ?? ""] ??
    "The file couldn't be processed. Try uploading it again."
  );
}
