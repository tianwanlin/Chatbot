import {
  PiThumbsDown,
  PiThumbsDownFill,
  PiThumbsUp,
  PiThumbsUpFill,
} from "react-icons/pi";
import { MdOutlineContentCopy, MdCheck } from "react-icons/md";
import { IoReload, IoClose } from "react-icons/io5";

type Props = {
  message: any;
  onCopy: () => void;
  onThumbsUp: () => void;
  onThumbsDown: () => void;
  onRegenerate: () => void;
  onCloseComment: () => void;
  onCommentChange: (value: string) => void;
};

export default function AssistantActions({
  message,
  onCopy,
  onThumbsUp,
  onThumbsDown,
  onRegenerate,
  onCloseComment,
  onCommentChange,
  onSubmitComment,
}: Props & { onSubmitComment: () => void }) {
  return (
    <>
      {/* Action Icons */}
      <div className="flex gap-2 mt-1">
        <button title="Copy" onClick={onCopy}>
          {message.feedbackState?.copied ? <MdCheck /> : <MdOutlineContentCopy />}
        </button>

        <button title="Good Response" onClick={onThumbsUp}>
          {message.feedbackState?.thumbsUp ? <PiThumbsUpFill /> : <PiThumbsUp />}
        </button>

        <button title="Bad Response" onClick={onThumbsDown}>
          {message.feedbackState?.thumbsDown ? <PiThumbsDownFill /> : <PiThumbsDown />}
        </button>

        <button title="Regenerate Answer" onClick={onRegenerate}>
          <IoReload />
        </button>
      </div>

      {/* Comment Box */}
      {message.showCommentBox && (
        <div className="mt-2 p-2 border border-gray-300 rounded-lg relative bg-gray-50">
          <button
            onClick={onCloseComment}
            className="absolute top-2 right-1 text-gray-500 hover:text-gray-800"
          >
            <IoClose />
          </button>

          <p className="text-sm">Tell us how we can improve:</p>
          <input
            type="text"
            className="w-full border text-sm bg-white border-gray-300 rounded my-2 p-2"
            onChange={(e) => onCommentChange(e.target.value)}
          />

          <div className="flex justify-end">
            <button
              className="bg-blue-600 text-sm text-white px-4 py-1 rounded-lg hover:bg-blue-700"
              onClick={() => {
                onSubmitComment(); 
                onCloseComment();  
              }}
            >
              Submit
            </button>
          </div>
        </div>
      )}
    </>
  );
}
