import { useDropzone } from 'react-dropzone'
import { Paperclip } from 'lucide-react'

interface Props {
  onFiles: (files: File[]) => void
  disabled?: boolean
}

export function AttachmentDropzone({ onFiles, disabled }: Props) {
  const { getRootProps, getInputProps } = useDropzone({ onDrop: onFiles, disabled })
  return (
    <div {...getRootProps()} data-testid="dropzone" className="gm-dropzone">
      <input {...getInputProps()} aria-label="Attach files" />
      <p className="mb-0 small d-flex align-items-center justify-content-center gap-2">
        <Paperclip size={14} /> Drop files here or click to attach
      </p>
    </div>
  )
}
