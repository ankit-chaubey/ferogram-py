Types
=====

The objects that client methods return and that handlers receive. Every one
keeps the original TL dict in ``raw``. `Message` is covered on the
:doc:`messages` page.

Chats and users
---------------

.. autoclass:: ferogram.types.Chat

.. autoclass:: ferogram.types.User

.. autoclass:: ferogram.types.UserFull

.. autoclass:: ferogram.types.Dialog

.. autoclass:: ferogram.types.ForumTopic

Members
-------

.. autoclass:: ferogram.types.ChatMember

.. autoclass:: ferogram.types.InviteLinkMember

.. autoclass:: ferogram.types.ReadParticipant

.. autoclass:: ferogram.types.AdminLogEvent

Message content
---------------

.. autoclass:: ferogram.types.MessageEntity

.. autoclass:: ferogram.types.Photo

.. autoclass:: ferogram.types.Document

.. autoclass:: ferogram.types.Video

.. autoclass:: ferogram.types.Audio

.. autoclass:: ferogram.types.Voice

.. autoclass:: ferogram.types.Sticker

Polls and stickers
------------------

.. autoclass:: ferogram.types.PollAnswer

.. autoclass:: ferogram.types.PollResults

.. autoclass:: ferogram.types.StickerSetInfo

Inline mode
-----------

.. autoclass:: ferogram.types.InlineMessageId

.. autoclass:: ferogram.types.InlineArticle

.. autoclass:: ferogram.types.InlinePhoto

.. autoclass:: ferogram.types.InlineDocument

.. autoclass:: ferogram.types.InlineResults
   :members: send

.. autoclass:: ferogram.types.InlineResult

.. autoclass:: ferogram.types.CallbackAnswer

Login and account
-----------------

.. autoclass:: ferogram.types.SentCode

.. autoclass:: ferogram.types.SentCodeType
   :members:
   :undoc-members:

.. autoclass:: ferogram.types.PasswordInfo

.. autoclass:: ferogram.types.Authorization

.. autoclass:: ferogram.types.NotifySettings

.. autoclass:: ferogram.types.BotInfo

Statistics
----------

.. autoclass:: ferogram.types.BroadcastStats

.. autoclass:: ferogram.types.MegagroupStats

Enums
-----

.. autoclass:: ferogram.types.ChatType
   :members:
   :undoc-members:

.. autoclass:: ferogram.types.ChatAction
   :members:
   :undoc-members:

.. autoclass:: ferogram.types.ParseMode
   :members:
   :undoc-members:

.. autoclass:: ferogram.types.PrivacyKey
   :members:
   :undoc-members:

.. autoclass:: ferogram.types.PrivacyRule
   :members:
   :undoc-members:
