Running in production
=====================

This page covers what matters once your bot or userbot has to stay up for days:
credentials, logs, shutting down cleanly, missed updates, proxies and keeping
the session safe.

Credentials
-----------

Keep secrets out of your source code. ``Client`` reads ``API_ID``, ``API_HASH``
and ``BOT_TOKEN`` from the environment when you leave them out:

.. code-block:: python

   app = Client("mybot")   # uses API_ID, API_HASH and BOT_TOKEN

Logging
-------

ferogram logs through the standard ``logging`` module under the name
``ferogram``. The simplest way to see the output is ``ferogram.logging.setup()``,
which configures both the Python and the Rust side of the library:

.. code-block:: python

   import logging
   import ferogram.logging

   ferogram.logging.setup(logging.INFO, rust_level=logging.WARNING)

``rust_level`` sets the level of the protocol internals separately, so you can
keep them quiet while your own code logs at ``INFO``. Use ``logging.DEBUG`` when
you are looking for a problem. Pass ``fmt`` for a plain format string instead of
the colored default. If you prefer to configure logging yourself, set the level
of ``logging.getLogger("ferogram")``.

Shutting down cleanly
---------------------

When ``run()`` is interrupted with Ctrl+C, the client saves its peer cache and
update state before it returns. A ``SIGTERM``, which is what ``systemctl stop``
and ``docker stop`` send, is not handled, so the process ends without saving.
Turn it into a cancellation of the main task, and ``run_until_disconnected()``
saves and returns:

.. code-block:: python

   import asyncio
   import signal
   from ferogram import Client

   app = Client("mybot")

   async def main():
       loop = asyncio.get_running_loop()
       loop.add_signal_handler(signal.SIGTERM, asyncio.current_task().cancel)
       await app.run_until_disconnected()
       await app.stop()

   asyncio.run(main())

Handlers are registered on ``app`` as usual before ``main()`` runs.

Updates missed while offline
----------------------------

By default a restarted client starts from the current state and skips whatever
arrived while it was down. Pass ``catch_up=True`` to resume from where the last
run stopped:

.. code-block:: python

   app = Client("mybot", catch_up=True)

The position is saved regularly and on shutdown, which is why the clean shutdown
above matters. The first run has nothing saved and starts fresh.

Load and rate limits
--------------------

Telegram limits how fast an account can send. ``flood_sleep_threshold`` is the
longest ``FloodWait``, in seconds, that the client waits out by itself. Longer
waits raise :class:`~ferogram.FloodWait`, see :doc:`errors`.

If your handlers are slow or updates come in bursts, these ``Client`` options
help:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Option
     - What it does
   * - ``workers``
     - How many updates are handled at the same time. The default is 4.
   * - ``update_queue_capacity``
     - How many updates can wait for a worker.
   * - ``update_overflow``
     - What happens when the queue is full: ``"drop_oldest"`` (default),
       ``"drop_newest"``, or ``None`` to wait and never drop.

A proxy
-------

``proxy`` is a SOCKS5 proxy, given as ``host:port`` or ``user:pass@host:port``.
A ``socks5://`` prefix is accepted:

.. code-block:: python

   app = Client("mybot", proxy="user:pass@127.0.0.1:1080")

For an MTProxy, pass its link instead:

.. code-block:: python

   app = Client("mybot", proxy_link="tg://proxy?server=...&port=443&secret=...")

Keeping the session
-------------------

The session file is saved in the working directory, so start the process from the
same directory every time. In a container, put it on a volume or use a session
string, see :doc:`getting-started`. If the disk is lost, a user account has to log
in again.

Run one process per session. Two processes that share a session can make
Telegram end it.

Running as a service
--------------------

With systemd, a unit like this starts the bot at boot and restarts it if it
crashes. ``WorkingDirectory`` decides where the session file lives:

.. code-block:: ini

   [Unit]
   Description=My ferogram bot
   After=network-online.target
   Wants=network-online.target

   [Service]
   WorkingDirectory=/home/bot/mybot
   EnvironmentFile=/home/bot/mybot/.env
   ExecStart=/home/bot/mybot/.venv/bin/python bot.py
   Restart=on-failure
   RestartSec=5

   [Install]
   WantedBy=multi-user.target

On Termux, run the bot inside ``tmux`` and call ``termux-wake-lock`` so Android
does not suspend it.
