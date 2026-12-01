
import { useEffect, useRef, useState } from 'react';

import DocumentUpload from '../components/documents/DocumentUpload';
import DocumentList from '../components/documents/DocumentList';
import SourceCitation from '../components/documents/SourceCitation';

import {
  listDocuments,
  uploadDocument,
  deleteDocument,
  askDocument,
  getErrorMessage,
} from '../services/ragApi';

import '../components/documents/documents.css';

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [question, setQuestion] = useState('');
  const [answers, setAnswers] = useState([]);

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const operationRef = useRef(false);
  const bottomRef = useRef(null);

  const busy =
    loading || uploading || asking || deleting;

  const selectedDocument = documents.find(
    (document) => document.document_id === selectedId
  );

  const refreshDocuments = async () => {
    const items = await listDocuments();

    setDocuments(items);

    setSelectedId((previous) => {
      if (
        items.some(
          (item) =>
            item.document_id === previous &&
            item.status === 'indexed'
        )
      ) {
        return previous;
      }

      return (
        items.find(
          (item) => item.status === 'indexed'
        )?.document_id || ''
      );
    });

    return items;
  };

  useEffect(() => {
    refreshDocuments()
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'nearest',
    });
  }, [answers, asking]);

  const handleRefresh = async () => {
    if (operationRef.current) return;

    operationRef.current = true;
    setLoading(true);
    setError('');
    setAnswers([]);

    try {
      await refreshDocuments();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      operationRef.current = false;
      setLoading(false);
    }
  };

  const handleUpload = async (file) => {
    if (operationRef.current) return;

    operationRef.current = true;
    setUploading(true);
    setError('');
    setNotice('');

    try {
      const document = await uploadDocument(file);

      await refreshDocuments();

      setSelectedId(document.document_id);
      setAnswers([]);
      setQuestion('');

      setNotice(
        'PDF uploaded and indexed successfully.'
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      operationRef.current = false;
      setUploading(false);
    }
  };

  const handleSelect = (documentId) => {
    if (busy || operationRef.current) return;

    setSelectedId(documentId);
    setAnswers([]);
    setQuestion('');
    setError('');
    setNotice('');
  };

  const handleDelete = async (document) => {
    if (operationRef.current) return;

    const confirmed = window.confirm(
      `Delete "${document.filename}" and its local index?`
    );

    if (!confirmed) return;

    operationRef.current = true;
    setDeleting(true);
    setError('');
    setNotice('');

    try {
      await deleteDocument(document.document_id);

      if (selectedId === document.document_id) {
        setAnswers([]);
        setQuestion('');
      }

      await refreshDocuments();

      setNotice('Document deleted successfully.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      operationRef.current = false;
      setDeleting(false);
    }
  };

  const handleAsk = async (event) => {
    event.preventDefault();

    const text = question.trim();

    if (
      !text ||
      !selectedId ||
      operationRef.current
    ) {
      return;
    }

    operationRef.current = true;
    setAsking(true);
    setError('');
    setNotice('');

    try {
      const result = await askDocument(
        selectedId,
        text
      );

      setAnswers((previous) => [
        ...previous,
        {
          question: text,
          ...result,
        },
      ]);

      setQuestion('');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      operationRef.current = false;
      setAsking(false);
    }
  };

  return (
    <div className="nova-documents">
      <header className="nova-doc-header">
        <div>
          <h1>Document Intelligence</h1>
          <p>
            Ask questions about your local documents.
          </p>
        </div>

        <button
          className="nova-secondary"
          disabled={busy}
          onClick={handleRefresh}
        >
          Refresh
        </button>
      </header>

      {error && (
        <div className="nova-error" role="alert">
          {error}
        </div>
      )}

      {notice && (
        <div className="nova-success" role="status">
          {notice}
        </div>
      )}

      <div className="nova-doc-layout">
        <aside className="nova-doc-sidebar">
          <DocumentUpload
            onUpload={handleUpload}
            disabled={busy}
            uploading={uploading}
          />

          {loading ? (
            <p className="nova-muted">
              Loading documents...
            </p>
          ) : (
            <DocumentList
              documents={documents}
              selectedId={selectedId}
              onSelect={handleSelect}
              onDelete={handleDelete}
              disabled={busy}
            />
          )}
        </aside>

        <section className="nova-qa">
          <div className="nova-qa-header">
            <h3>Document Q&A</h3>

            <p>
              {selectedDocument
                ? selectedDocument.filename
                : 'Select or upload a PDF to begin.'}
            </p>

            {selectedDocument && (
              <span className="nova-status indexed">
                Indexed · Ready
              </span>
            )}
          </div>

          <div className="nova-answers">
            {answers.length === 0 && !asking && (
              <div className="nova-empty">
                <h2>
                  {selectedDocument
                    ? 'Ask your document anything'
                    : 'Your local knowledge workspace'}
                </h2>

                <p>
                  Nova retrieves relevant passages and
                  generates answers with source citations.
                </p>

                {selectedDocument && (
                  <button
                    className="nova-secondary"
                    disabled={busy}
                    onClick={() =>
                      setQuestion(
                        'What is the main objective of this document?'
                      )
                    }
                  >
                    Try an example question
                  </button>
                )}
              </div>
            )}

            {answers.map((item, index) => (
              <article
                key={index}
                className="nova-answer-group"
              >
                <div className="nova-question">
                  {item.question}
                </div>

                <div className="nova-answer">
                  <strong>Nova</strong>

                  <p>{item.answer}</p>

                  <div className="nova-answer-meta">
                    <span>
                      {item.has_evidence
                        ? 'Sources retrieved'
                        : 'Insufficient evidence'}
                    </span>

                    <span>
                      {(
                        (
                          item.retrieval_time_ms +
                          item.generation_time_ms
                        ) / 1000
                      ).toFixed(2)} s
                    </span>

                    <span>
                      {item.has_evidence &&
                      item.generation_time_ms === 0
                        ? 'Exact extraction'
                        : item.model}
                    </span>
                  </div>

                  {item.sources?.length > 0 && (
                    <div className="nova-sources">
                      <h4>Source evidence</h4>

                      {item.sources.map((source) => (
                        <SourceCitation
                          key={source.chunk_id}
                          source={source}
                        />
                      ))}
                    </div>
                  )}
                </div>
              </article>
            ))}

            {asking && (
              <div className="nova-thinking">
                Searching local documents and
                preparing your answer...
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          <form
            className="nova-question-form"
            onSubmit={handleAsk}
          >
            <textarea
              value={question}
              maxLength={1000}
              rows={2}
              placeholder="Ask a question about the selected PDF..."
              disabled={!selectedId || busy}
              onChange={(event) =>
                setQuestion(event.target.value)
              }
              onKeyDown={(event) => {
                if (
                  event.key === 'Enter' &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  handleAsk(event);
                }
              }}
            />

            <button
              type="submit"
              className="nova-primary"
              disabled={
                busy ||
                !selectedId ||
                !question.trim()
              }
            >
              {asking ? 'Searching...' : 'Ask Nova'}
            </button>
          </form>

          <footer className="nova-doc-footer">
            Local retrieval · Source citations ·
            AI answers may contain errors
          </footer>
        </section>
      </div>
    </div>
  );
}
