'use client'

import { useState, useRef, useEffect } from 'react'

interface InfoTooltipProps {
  /** Testo da mostrare nel popup */
  content: string | React.ReactNode
  /** Posizione del popup rispetto all'icona */
  position?: 'top' | 'bottom' | 'left' | 'right'
  /** Dimensione dell'icona */
  size?: 'sm' | 'md' | 'lg'
  /** Classe CSS aggiuntiva per il contenitore */
  className?: string
}

export default function InfoTooltip({
  content,
  position = 'top',
  size = 'md',
  className = '',
}: InfoTooltipProps) {
  const [isOpen, setIsOpen] = useState(false)
  const tooltipRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)

  // Chiudi il tooltip quando si clicca fuori
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (
        tooltipRef.current &&
        buttonRef.current &&
        !tooltipRef.current.contains(event.target as Node) &&
        !buttonRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
      return () => {
        document.removeEventListener('mousedown', handleClickOutside)
      }
    }
  }, [isOpen])

  const sizeClasses = {
    sm: 'w-3 h-3 text-xs',
    md: 'w-4 h-4 text-sm',
    lg: 'w-5 h-5 text-base',
  }

  const positionClasses = {
    top: 'bottom-full left-1/2 -translate-x-1/2 mb-2',
    bottom: 'top-full left-1/2 -translate-x-1/2 mt-2',
    left: 'right-full top-1/2 -translate-y-1/2 mr-2',
    right: 'left-full top-1/2 -translate-y-1/2 ml-2',
  }

  return (
    <span className={`relative inline-flex items-center ${className}`} style={{ display: 'inline-flex' }}>
      <button
        ref={buttonRef}
        type="button"
        onClick={(e) => {
          e.preventDefault()
          e.stopPropagation()
          setIsOpen(!isOpen)
        }}
        className="inline-flex items-center justify-center rounded-full bg-blue-500 text-white border-2 border-blue-600 hover:bg-blue-600 hover:border-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-1 transition-colors cursor-pointer shadow-md"
        aria-label="Mostra informazioni"
        aria-expanded={isOpen}
        style={{ 
          width: size === 'sm' ? '20px' : size === 'md' ? '24px' : '28px', 
          height: size === 'sm' ? '20px' : size === 'md' ? '24px' : '28px',
          fontSize: size === 'sm' ? '13px' : size === 'md' ? '15px' : '17px',
          lineHeight: '1',
          flexShrink: 0,
          display: 'inline-flex'
        }}
      >
        <span className="font-bold leading-none select-none" style={{ fontWeight: 700 }}>i</span>
      </button>

      {isOpen && (
        <div
          ref={tooltipRef}
          className={`absolute z-50 w-64 max-w-[calc(100vw-2rem)] rounded-lg border border-gray-200 bg-white p-4 shadow-lg ${positionClasses[position]}`}
          role="tooltip"
        >
          {/* Freccia del tooltip */}
          <div
            className={`absolute ${
              position === 'top'
                ? 'top-full left-1/2 -translate-x-1/2 border-l-8 border-r-8 border-t-8 border-transparent border-t-gray-200'
                : position === 'bottom'
                  ? 'bottom-full left-1/2 -translate-x-1/2 border-l-8 border-r-8 border-b-8 border-transparent border-b-gray-200'
                  : position === 'left'
                    ? 'left-full top-1/2 -translate-y-1/2 border-t-8 border-b-8 border-l-8 border-transparent border-l-gray-200'
                    : 'right-full top-1/2 -translate-y-1/2 border-t-8 border-b-8 border-r-8 border-transparent border-r-gray-200'
            }`}
          />
          <div
            className={`absolute ${
              position === 'top'
                ? 'top-full left-1/2 -translate-x-1/2 -mt-px border-l-8 border-r-8 border-t-8 border-transparent border-t-white'
                : position === 'bottom'
                  ? 'bottom-full left-1/2 -translate-x-1/2 -mb-px border-l-8 border-r-8 border-b-8 border-transparent border-b-white'
                  : position === 'left'
                    ? 'left-full top-1/2 -translate-y-1/2 -ml-px border-t-8 border-b-8 border-l-8 border-transparent border-l-white'
                    : 'right-full top-1/2 -translate-y-1/2 -mr-px border-t-8 border-b-8 border-r-8 border-transparent border-r-white'
            }`}
          />

          {/* Contenuto */}
          <div className="text-sm text-gray-700 leading-relaxed">
            {typeof content === 'string' ? (
              <p>{content}</p>
            ) : (
              content
            )}
          </div>

          {/* Pulsante chiudi */}
          <button
            onClick={() => setIsOpen(false)}
            className="absolute top-2 right-2 text-gray-400 hover:text-gray-600 focus:outline-none"
            aria-label="Chiudi"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}
    </span>
  )
}

