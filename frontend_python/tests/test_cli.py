from frontend.cli import build_parser


def test_parser_submit():
    parser = build_parser()
    args = parser.parse_args(
        ["submit", "--name", "Sample", "--type", "computation", "--payload", "{\"value\": 1}"]
    )
    assert args.command == "submit"
    assert args.name == "Sample"
    assert args.task_type == "computation"


def test_parser_health():
    parser = build_parser()
    args = parser.parse_args(["health"])
    assert args.command == "health"
