import React, { useState, useCallback, useRef } from 'react';
import toast from 'react-hot-toast';

interface LaTeXEditorProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
  readonly?: boolean;
  showActions?: boolean;
  onCopy?: () => void;
  onReset?: () => void;
}

/**
 * LaTeXEditor Component
 * 
 * Editable LaTeX text area with copy/reset functionality
 * Includes syntax highlighting and useful shortcuts
 */
const LaTeXEditor: React.FC<LaTeXEditorProps> = ({
  value,
  onChange,
  placeholder = 'LaTeX will appear here...',
  className = '',
  readonly = false,
  showActions = true,
  onCopy,
  onReset,
}) => {
  const [isDirty, setIsDirty] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newValue = e.target.value;
    onChange(newValue);
    setIsDirty(true);
  }, [onChange]);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(value);
      toast.success('LaTeX copied to clipboard');
      if (onCopy) {
        onCopy();
      }
    } catch (error) {
      // Fallback for older browsers
      if (textareaRef.current) {
        textareaRef.current.select();
        textareaRef.current.setSelectionRange(0, value.length);
        
        try {
          document.execCommand('copy');
          toast.success('LaTeX copied to clipboard');
          if (onCopy) {
            onCopy();
          }
        } catch (fallbackError) {
          toast.error('Failed to copy to clipboard');
        }
      }
    }
  }, [value, onCopy]);

  const handleReset = useCallback(() => {
    onChange('');
    setIsDirty(false);
    toast.success('LaTeX cleared');
    if (onReset) {
      onReset();
    }
  }, [onChange, onReset]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Ctrl/Cmd + A: Select all
    if ((e.ctrlKey || e.metaKey) && e.key === 'a') {
      e.preventDefault();
      textareaRef.current?.select();
    }

    // Ctrl/Cmd + C: Copy (when text is selected)
    if ((e.ctrlKey || e.metaKey) && e.key === 'c' && !readonly) {
      // Let default behavior handle this, but also trigger our copy if all text is selected
      const textarea = textareaRef.current;
      if (textarea && textarea.selectionStart === 0 && textarea.selectionEnd === value.length) {
        handleCopy();
      }
    }

    // Tab: Insert spaces instead of changing focus
    if (e.key === 'Tab' && !readonly) {
      e.preventDefault();
      const textarea = textareaRef.current;
      if (textarea) {
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        const newValue = value.substring(0, start) + '  ' + value.substring(end);
        onChange(newValue);
        
        // Restore cursor position
        setTimeout(() => {
          textarea.setSelectionRange(start + 2, start + 2);
        }, 0);
      }
    }
  }, [value, onChange, readonly, handleCopy]);

  const lineCount = value.split('\n').length;
  const charCount = value.length;

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Editor */}
      <div className="flex-1 relative">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          readOnly={readonly}
          className={`
            latex-editor input-field
            w-full h-full resize-none
            ${readonly ? 'bg-gray-50 cursor-default' : ''}
          `}
          spellCheck={false}
          autoComplete="off"
          autoCorrect="off"
          autoCapitalize="off"
        />
        
        {/* Character/line count */}
        <div className="absolute bottom-2 right-2 text-xs text-gray-400 bg-white/80 px-2 py-1 rounded">
          {lineCount} lines • {charCount} chars
        </div>
      </div>

      {/* Actions */}
      {showActions && (
        <div className="flex gap-2 mt-3 pt-3 border-t border-gray-200">
          <button
            onClick={handleCopy}
            disabled={!value.trim()}
            className="btn-primary flex-1 disabled:opacity-50 disabled:cursor-not-allowed"
            title="Copy LaTeX to clipboard"
          >
            <span className="mr-2">📋</span>
            Copy LaTeX
          </button>
          
          {!readonly && (
            <button
              onClick={handleReset}
              disabled={!value.trim()}
              className="btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              title="Clear LaTeX"
            >
              <span className="mr-2">🗑️</span>
              Clear
            </button>
          )}
        </div>
      )}

      {/* Dirty indicator */}
      {isDirty && !readonly && (
        <div className="text-xs text-amber-600 mt-1 flex items-center gap-1">
          <span>●</span>
          <span>Modified</span>
        </div>
      )}

      {/* LaTeX shortcuts help */}
      {!readonly && (
        <details className="mt-2">
          <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-700">
            LaTeX shortcuts
          </summary>
          <div className="text-xs text-gray-600 mt-2 space-y-1 bg-gray-50 p-2 rounded">
            <div><kbd className="bg-gray-200 px-1 rounded">Tab</kbd> Insert spaces</div>
            <div><kbd className="bg-gray-200 px-1 rounded">Ctrl+A</kbd> Select all</div>
            <div><kbd className="bg-gray-200 px-1 rounded">Ctrl+C</kbd> Copy selected</div>
          </div>
        </details>
      )}
    </div>
  );
};

export default LaTeXEditor;